import cv2, json, time, numpy as np
from pathlib import Path
from shapely.geometry import Polygon, Point, box, LineString
from . import C, ROOT, OUT
from .calibrate import validate, project
from .track import Tracks
from .roles import Roles
from .conflict import interval
from .alerts import decide
from .geometry import blocked
from .privacy import paths


def unknown(reason):
    return dict(
        **decide(0, 0, None, None), reason=reason, simple="UNCERTAIN", speed=None
    )


class Monitor:
    def __init__(self, site, fps):
        self.tracks = Tracks(fps)
        self.roles = Roles()
        self.hist = {}
        self.last = None
        self.pair = None
        self.count = 0
        self.crossed = set()
        self.site = site
        self.h, self.err = validate(site)
        self.lane, self.crossing, self.stop = [
            Polygon([project(self.h, p) for p in site[k]])
            for k in ["lane", "crossing", "stop"]
        ]
        self.zone = Polygon(site["stop"])

    def process(self, raw, t, problem=""):
        if self.last is not None and not 0 < t - self.last <= C["max_gap"]:
            self.hist.clear()
            self.last = t
            self.roles = Roles()
            return unknown("timestamp gap"), []
        self.last = t
        items = self.roles.assign(self.tracks.update(raw, t))
        try:
            for a in items:
                x, y, u, v = a.get("contact", a["box"])
                a["xy"] = project(self.h, [(x + u) / 2, v])
        except ValueError:
            return unknown("projection"), []
        if problem:
            self.hist.clear()
            return unknown(problem), []
        persons = [i for i in items if i["kind"] == "pedestrian"]
        riders = [i for i in items if i["kind"] == "rider"]
        buses = [i for i in items if i["kind"] == "bus"]
        if (
            problem
            or len(riders) != 1
            or len(persons) != 1
            or any(i["confidence"] < C["min_confidence"] for i in persons + riders)
        ):
            self.hist.clear()
            return unknown(
                problem or "missing, ambiguous or low confidence tracks"
            ), items
        r, p = riders[0], persons[0]
        ids = (r["id"], p["id"])
        if self.pair != ids:
            self.pair = ids
            self.hist.clear()
        if not self.lane.covers(Point(r["xy"])):
            return unknown("rider outside corridor"), items
        vr = []
        for a in [r, p]:
            hist = self.hist.setdefault(a["id"], [])
            hist.append((t, np.array(a["xy"])))
            hist[:] = [s for s in hist if t - s[0] <= C["velocity_window"]]
            if len(hist) > 1:
                vr.append((hist[-1][1] - hist[0][1]) / (t - hist[0][0]))
        if len(vr) != 2:
            return unknown("warming tracks"), items
        speed = -float(vr[0][1])
        walk = float(vr[1][0])
        px, py = p["xy"]
        rx, ry = r["xy"]
        simple = (
            "WARN"
            if speed > 0
            and ry >= py
            and r["vehicle"] == "motorcycle"
            and self.crossing.covers(Point(px, py))
            else "NO_ALERT"
        )

        def uncertain(reason):
            return {**unknown(reason), "simple": simple, "speed": speed}, items

        if not C["min_walk_speed"] <= abs(walk) <= C["max_walk_speed"]:
            return uncertain("walking velocity unresolved")
        if not self.crossing.covers(Point(px, py)):
            return unknown("pedestrian outside crossing model"), items
        l, _, u, _ = self.lane.bounds
        band = self.lane.intersection(LineString([(l, py), (u, py)]))
        if band.geom_type != "LineString" or band.is_empty:
            return unknown("lane geometry"), items
        window = interval(px, walk, [band.bounds[0], band.bounds[2]])
        if band.intersects(Point(px, py)) and p["id"] not in self.crossed:
            self.crossed.add(p["id"])
            self.count += 1
        if len(buses) != 1 or buses[0]["confidence"] < C["min_confidence"]:
            return uncertain("bus presence unresolved")
        if (
            self.zone.intersection(box(*buses[0]["box"])).area / self.zone.area
            < C["bus_overlap"]
        ):
            return uncertain("bus outside surveyed footprint")
        d = decide(
            ry - py, speed, window, blocked(r["xy"], p["xy"], self.stop.exterior.coords)
        )
        d.update(
            speed=speed,
            simple="WARN"
            if speed > 0 and ry >= py and r["vehicle"] == "motorcycle"
            else "NO_ALERT",
            rider=r["id"],
            pedestrian=p["id"],
        )
        return d, items


def annotate(frame, items, d, mode):
    f = frame.copy()
    for i in items:
        x, y, u, v = map(int, i["box"])
        cv2.rectangle(f, (x, y), (u, v), (44, 221, 245), 2)
        cv2.putText(
            f,
            i["kind"] + " " + i["id"][:4],
            (x, max(18, y - 4)),
            0,
            0.52,
            (255, 245, 80),
            2,
        )
    if mode == "live-sim":
        text = d["state"] + ("   SLOW DOWN" if d["state"] == "WARN" else "")
        cv2.putText(f, text, (25, 44), 0, 1, (30, 100, 254), 3)
    return f


def run(
    src,
    site=ROOT / "site.json",
    mode="shadow",
    limit=0,
    display=False,
    callback=None,
    folder=OUT,
    detector=None,
):
    from .detect import Detector

    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    live = src.isdigit() or "://" in src
    cap = cv2.VideoCapture(int(src) if src.isdigit() else src)
    if not cap.isOpened():
        raise ValueError("Cannot open input")
    fps = cap.get(cv2.CAP_PROP_FPS) or C["fallback_fps"]
    engine = detector or Detector()
    monitor = None
    problem = ""
    try:
        monitor = Monitor(json.loads(Path(site).read_text()), fps)
        from .health import Health

        health = Health(monitor.site)
    except (OSError, ValueError, KeyError, TypeError, cv2.error, IndexError):
        monitor = None
        problem = "missing or invalid calibration"
    untracked = Tracks(fps)
    role = Roles()
    last_t = None
    durations = []
    counts = {}
    states = {}
    begin = time.perf_counter()
    with (
        (folder / "events.jsonl").open("w") as events,
        (folder / "paths.jsonl").open("w") as tracks,
    ):
        try:
            while not limit or len(durations) < limit:
                tic = time.perf_counter()
                ok, f = cap.read()
                if not ok:
                    if live:
                        events.write(
                            json.dumps(
                                dict(
                                    timestamp=tic - begin,
                                    ids=[],
                                    latency=time.perf_counter() - tic,
                                    **unknown("camera disconnected"),
                                )
                            )
                            + "\n"
                        )
                    break
                t = (
                    time.perf_counter() - begin
                    if live
                    else cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
                )
                raw = engine(f)
                for label, score, _ in raw:
                    if score >= C["min_confidence"]:
                        counts[label] = counts.get(label, 0) + 1
                if monitor and monitor.site["size"] != [f.shape[1], f.shape[0]]:
                    monitor = None
                    problem = "resolution mismatch"
                if monitor:
                    d, items = monitor.process(raw, t, health.check(f, raw))
                else:
                    d = unknown(problem)
                    items = (
                        role.assign(untracked.update(raw, t))
                        if last_t is None or t > last_t
                        else []
                    )
                    last_t = t
                overlay = annotate(f, items, d, mode) if display or callback else None
                d.update(
                    timestamp=t,
                    ids=[a["id"] for a in items if a["id"]],
                    crossings=monitor.count if monitor else 0,
                )
                dt = time.perf_counter() - tic
                d.update(
                    latency=dt, alert_time=t + dt if d["state"] == "WARN" else None
                )
                durations.append(dt)
                states[d["state"]] = states.get(d["state"], 0) + 1
                events.write(json.dumps(d) + "\n")
                for row in paths(items, t):
                    tracks.write(json.dumps(row) + "\n")
                if callback:
                    callback(overlay, d)
                if display:
                    cv2.imshow(
                        "Drishti | NO_ALERT does not establish crossing conditions",
                        overlay,
                    )
                    if cv2.waitKey(1) == 27:
                        break
        finally:
            cap.release()
            if display:
                cv2.destroyAllWindows()
    if not durations:
        raise ValueError("No decoded frames")
    result = dict(
        frames=len(durations),
        fps=len(durations) / (time.perf_counter() - begin),
        mean_ms=float(np.mean(durations) * 1000),
        p95_ms=float(np.percentile(durations, 95) * 1000),
        backend=engine.backend,
        counts=counts,
        states=states,
        rms_m=monitor.err if monitor else None,
    )
    (folder / "benchmark.json").write_text(json.dumps(result, indent=2))
    return result
