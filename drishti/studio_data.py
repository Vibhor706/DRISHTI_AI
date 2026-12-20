"""Adapters from the decision core to paged playback data."""

from . import D, C, OUT
from .geometry import bus
from .conflict import conflict
from .eval import report
import time
import json
import base64
import shutil
import io
import csv
import numpy as np
import cv2
import av
from fastapi.responses import StreamingResponse

B = C["ui"]["block"]


def dump(p, v):
    p.write_text(json.dumps(v, allow_nan=False, separators=(",", ":")), encoding="utf8")


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def pages(p):
    for f in sorted((p / "blocks").glob("*.json"), key=lambda x: int(x.stem)):
        d = read(f)
        for row in zip(*d.values()):
            yield dict(zip(d, row))


class Pack:
    def __init__(self, p, layout, kind):
        self.p = p
        self.path = p / "work"
        shutil.rmtree(self.path, ignore_errors=True)
        self.path.mkdir()
        self.s = dict(
            layout=layout,
            kind=kind,
            block=B,
            times=[],
            events=[],
            counts={},
            lanes=[],
            speeds=[],
            uncertain=0,
        )
        self.seen = set()
        self.prev = None
        self.block = {}
        self.idx = 0

    def append(self, t, d, items, r=None, p=None):
        state = d.get("state")
        k = len(self.s["times"])
        self.s["times"].append(round(t, 6))
        if state != self.prev and state in ["WARN", "UNCERTAIN"]:
            self.s["events"].append([k, state])
        self.prev = state
        if state == "UNCERTAIN":
            self.s["uncertain"] += 1
        if d.get("speed") and d["speed"] > 0:
            self.s["speeds"].append(d["speed"])
        mask = 0
        for kind, uid, *_ in items:
            if kind in ["rider", "pedestrian", "bus"]:
                mask |= 1 << ["rider", "pedestrian", "bus"].index(kind)
            if (uid, kind) not in self.seen:
                self.seen.add((uid, kind))
                self.s["counts"][kind] = self.s["counts"].get(kind, 0) + 1
        self.s["lanes"].append(mask)
        hit = (
            conflict(d["eta"], d["interval"], d["margin"])
            if d.get("eta") != None
            else None
        )
        row = dict(
            t=t,
            state=state,
            items=items,
            r=r,
            p=p,
            hit=hit,
            **{
                n: d.get(n)
                for n in (
                    "event",
                    "eta",
                    "interval",
                    "margin",
                    "blocked",
                    "latency",
                    "speed",
                    "simple",
                    "reason",
                    "pair",
                )
            },
        )
        for name, val in row.items():
            self.block.setdefault(name, []).append(val)
        if len(self.block["t"]) == B:
            self.flush()

    def flush(self):
        if self.block:
            dump(self.path / f"{self.idx}.json", self.block)
            self.idx += 1
            self.block = {}

    def finish(self):
        self.flush()
        p = self.p
        if not self.idx:
            raise ValueError("empty")
        self.s["speed"] = (
            float(np.median(self.s["speeds"])) if self.s["speeds"] else None
        )
        del self.s["speeds"]
        self.s["lead"] = {}
        pair = None
        seen = None
        for i in reversed(range(self.idx)):
            a = read(self.path / f"{i}.json")
            for j in reversed(range(len(a["t"]))):
                if not a["pair"][j] or a["pair"][j] != pair:
                    seen = None
                pair = a["pair"][j]
                if a["blocked"][j] is False:
                    seen = a["t"][j]
                if a["state"][j] == "WARN" and seen != None:
                    self.s["lead"][i * B + j] = seen - a["t"][j] - a["latency"][j]
        shutil.rmtree(p / "blocks", ignore_errors=True)
        self.path.rename(p / "blocks")
        dump(p / "summary.new", self.s)
        (p / "summary.new").replace(p / "summary.json")
        (p / "privacy.mp4").unlink(missing_ok=True)


def example(folder):
    l, u = D["lanes"]
    poly = bus(D["stops"][0])
    uv = lambda x, y: [round(450 + x * 53), round(562 - y * 14)]
    pack = Pack(
        folder,
        dict(
            stop=poly,
            lane=[[l, 0], [u, 0], [u, D["start_y"]], [l, D["start_y"]]],
            pixels=[uv(*q) for q in poly],
        ),
        "SYNTHETIC",
    )
    for a in map(json.loads, (OUT / "demo.jsonl").read_text().splitlines()):
        t = a["timestamp"]
        r = a["rider"]
        p = a["pedestrian"]
        items = []
        for k, uid, z in [("rider", "R1", r), ("pedestrian", "P1", p)]:
            x, y = uv(*z)
            items.append([k, uid, [x - 14, y - 14, x + 14, y + 14], z])
        items.append(["bus", "B1", uv(*poly[-1]) + uv(*poly[1]), None])
        pack.append(
            t,
            dict(
                **a,
                speed=D["speed"],
                pair="example",
                simple="WARN" if r[1] >= 0 else "NO_ALERT",
            ),
            items,
            r,
            p,
        )
    pack.s["benchmark"] = (OUT / "synthetic.md").read_text(encoding="utf8")
    pack.finish()


def analyse(folder, site, preset, update):
    from .detect import Detector
    from .pipeline import Monitor, annotate
    from .health import Health
    from .track import Tracks
    from .roles import Roles

    m = read(folder / "meta.json")
    update(stage="Reading recording", total=m["frames"])
    det = Detector()
    layout = None
    if site:
        mon = Monitor(site, m["fps"])
        health = Health(site)
        layout = dict(
            stop=list(mon.stop.exterior.coords)[:-1],
            lane=list(mon.lane.exterior.coords)[:-1],
            pixels=site["stop"],
            error=mon.err,
        )
    else:
        tracks = Tracks(m["fps"])
        roles = Roles()
    from collections import deque

    recent = deque(maxlen=30)
    pack = Pack(folder, layout, "REAL-VIDEO")
    start = time.perf_counter()
    with av.open(str(folder / "video.mp4")) as a:
        tic = time.perf_counter()
        for i, frame in enumerate(a.decode(video=0)):
            t = float(frame.pts * frame.time_base)
            img = frame.to_ndarray(format="bgr24")
            scale = min(1, C["ui"]["presets"][preset] / max(img.shape[:2]))
            small = cv2.resize(img, None, fx=scale, fy=scale) if scale < 1 else img
            raw = [(l, c, [float(q) / scale for q in z]) for l, c, z in det(small)]
            if site:
                d, rows = mon.process(raw, t, health.check(img, raw))
            else:
                d = {}
                rows = roles.assign(tracks.update(raw, t))
            items = [
                [z["kind"], z["id"][:10], [round(x, 1) for x in z["box"]], z.get("xy")]
                for z in rows
            ]
            positions = {z["id"]: z.get("xy") for z in rows}
            if d.get("rider"):
                d["pair"] = d["rider"][:10] + d["pedestrian"][:10]
            d["latency"] = time.perf_counter() - tic
            pack.append(
                t,
                d,
                items,
                positions.get(d.get("rider")),
                positions.get(d.get("pedestrian")),
            )
            recent.append(time.perf_counter() - tic)
            kw = {}
            if i % 5 == 0:
                view = annotate(img, rows, d, "shadow")
                kw["thumb"] = base64.b64encode(
                    cv2.imencode(
                        ".jpg",
                        cv2.resize(
                            view, None, fx=360 / img.shape[1], fy=360 / img.shape[1]
                        ),
                    )[1]
                ).decode()
                kw["stage"] = "Detecting • tracking" + (
                    " • mapping to road • checking sight lines" if site else ""
                )
            update(frames=i + 1, fps=len(recent) / sum(recent), **kw)
            tic = time.perf_counter()
    update(stage="Writing results")
    pack.s.update(
        preset=preset, fps=(i + 1) / (time.perf_counter() - start), backend=det.backend
    )
    pack.finish()


def sweep(p, event):
    s = read(p / "summary.json")
    layout = s["layout"]
    if not layout:
        return {}
    runs = []
    last = None
    for i, row in enumerate(pages(p)):
        if (
            row["pair"]
            and row["state"] != "UNCERTAIN"
            and row["eta"] is not None
            and row["eta"] >= 0
        ):
            if last != row["pair"]:
                runs.append([i, []])
            runs[-1][1].append((row["t"], row["r"], row["p"]))
            last = row["pair"]
        else:
            last = None
    if event >= 0:
        runs = [r for r in runs if r[0] <= event < r[0] + len(r[1])]
    if not runs:
        return {}
    poly = layout["stop"]
    base = min(y for x, y in poly)
    import shapely

    lines = shapely.linestrings([[r, pt] for _, run in runs for _, r, pt in run])
    masks = {}

    def calc(b):
        q = [(x, y + b - base) for x, y in poly]
        measures = []
        offset = 0
        hits = shapely.intersects(lines, shapely.Polygon(q))
        masks[b] = "".join(np.where(hits, "1", "0"))

        for _, samples in runs:
            indexes = np.flatnonzero(hits[offset : offset + len(samples)])
            offset += len(samples)
            first = int(indexes[-1] + 1) if len(indexes) else 0
            if first >= len(samples):
                continue
            t = samples[first][0]
            if len(samples) < 2:
                continue
            remaining = samples[-1][0] - t
            v = (samples[0][1][1] - samples[-1][1][1]) / (
                samples[-1][0] - samples[0][0]
            )
            if v > 0:
                measures.append([remaining * v, remaining])
        return np.median(measures, axis=0).tolist() if measures else [None, None]

    return dict(
        base=base,
        current=calc(base),
        curve=[calc(i) for i in range(C["ui"]["max_setback"] + 1)],
        segments=len(runs),
        occlusion=[masks[i] for i in range(C["ui"]["max_setback"] + 1)],
        ranges=[[i, i + len(z) - 1] for i, z in runs],
    )


def export(p, kind):
    def stream():
        if kind == "csv":
            names = [
                "t",
                "state",
                "event",
                "eta",
                "interval",
                "blocked",
                "margin",
                "latency",
                "speed",
                "simple",
                "reason",
                "pair",
            ]
            yield ",".join(names) + "\n"
            for r in pages(p):
                f = io.StringIO()
                csv.writer(f).writerow([r[k] for k in names])
                yield f.getvalue()
        else:
            yield '{"summary":' + json.dumps(read(p / "summary.json")) + ',"frames":['
            for i, r in enumerate(pages(p)):
                yield ("," if i else "") + json.dumps(r)
            yield "]}"

    return StreamingResponse(
        stream(),
        media_type="text/csv" if kind == "csv" else "application/json",
        headers={
            "Content-Disposition": "attachment; filename="
            + ("events.csv" if kind == "csv" else "results.json")
        },
    )


def privacy(p, update):
    from fractions import Fraction

    m = read(p / "meta.json")
    tmp = p / "blur.part.mp4"
    try:
        with (
            av.open(str(p / "video.mp4")) as source,
            av.open(str(tmp), "w", options={"movflags": "+faststart"}) as out,
        ):
            stream = out.add_stream(
                "libx264", rate=Fraction(max(m["fps"], 1)).limit_denominator(10000)
            )
            stream.cctx.width = m["width"]
            stream.cctx.height = m["height"]
            stream.cctx.pix_fmt = "yuv420p"
            stream.cctx.time_base = Fraction(1, 90000)
            stream.cctx.options = {"preset": "veryfast"}
            for i, (f, row) in enumerate(zip(source.decode(video=0), pages(p))):
                image = f.to_ndarray(format="bgr24")
                tiny = cv2.resize(image, (12, 8), interpolation=cv2.INTER_AREA)
                blurred = cv2.resize(
                    cv2.GaussianBlur(tiny, (5, 5), 0),
                    (m["width"], m["height"]),
                    interpolation=cv2.INTER_LINEAR,
                )
                for _, _, b, _ in row["items"]:
                    cv2.rectangle(
                        blurred,
                        tuple(map(int, b[:2])),
                        tuple(map(int, b[2:])),
                        (250, 220, 70),
                        2,
                    )
                frame = av.VideoFrame.from_ndarray(blurred, format="bgr24")
                frame.pts = f.pts
                frame.time_base = f.time_base
                for pkt in stream.encode(frame):
                    out.mux(pkt)
                update(frames=i + 1, total=m["frames"], stage="Rendering blurred video")
            for pkt in stream.encode():
                out.mux(pkt)
        tmp.replace(p / "privacy.mp4")
    finally:
        tmp.unlink(missing_ok=True)


def compare_labels(home):
    rows = []
    for file in home.glob("*/review.json"):
        p = file.parent
        if not (p / "summary.json").exists():
            continue
        s = read(p / "summary.json")
        if s["kind"] != "REAL-VIDEO" or not s["layout"]:
            continue
        r = read(file)
        if r["split"] != "test":
            continue
        rec = dict(
            **r,
            duration=read(p / "meta.json")["duration"],
            unknown=bool(s["uncertain"]),
            simple=None,
            drishti=None,
        )
        for d in pages(p):
            for key, target in [("simple", "simple"), ("state", "drishti")]:
                if d[key] == "WARN" and rec[target] == None:
                    rec[target] = d["t"] + d["latency"]
        rows.append(rec)
    return report(rows) if rows else ""
