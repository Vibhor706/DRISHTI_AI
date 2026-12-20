from . import OUT, C, D, ROOT
from .alerts import decide
from .conflict import interval
from .geometry import blocked, bus
from .eval import report
import random, json, time


def write(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def generate():
    rng = random.Random(C["seed"])
    rows = []
    labels = []
    pred = []
    for weather, scale in D["condition_noise"].items():
        for n in range(D["cases"]):
            v = rng.choice(D["speeds"])
            w = rng.uniform(*D["walk_range"])
            x = rng.uniform(*D["ped_range"])
            r = (D["rider_x"], D["start_y"])
            poly = bus(rng.choice(D["offsets"]))

            def hidden(t):
                return blocked((r[0], r[1] - v * t), (x + w * t, 0), poly)

            a, b = interval(x, w, D["lanes"])
            arrival = r[1] / v
            truth = (
                ("hidden" if hidden(0) else "visible") if a <= arrival <= b else "none"
            )
            lo, hi = 0, arrival
            for _ in range(32):
                m = (lo + hi) / 2
                if hidden(m):
                    lo = m
                else:
                    hi = m
            t = time.perf_counter()
            noise = lambda: rng.gauss(0, D["noise"] * scale)
            xx = x + noise()
            y = r[1] + noise()
            speed = v + noise()
            ok = rng.random() > D["dropout"] * scale
            simple = ok and D["crossing_start"] <= xx <= D["crossing_end"] and speed > 0
            delay = time.perf_counter() - t
            d = decide(
                y,
                speed,
                interval(xx, w + noise(), D["lanes"]),
                blocked((r[0], y), (xx, 0), poly),
                valid=ok,
            )
            dt = time.perf_counter() - t
            key = f"{weather}-{n}"
            labels.append(
                dict(
                    clip=key,
                    condition=weather,
                    truth=truth,
                    visible=hi if hidden(0) else 0,
                    duration=D["exposure"],
                )
            )
            pred.append(
                dict(
                    clip=key,
                    simple=delay if simple else None,
                    drishti=dt if d["state"] == "WARN" else None,
                    unknown=d["state"] == "UNCERTAIN",
                    latency=dt,
                    **d,
                )
            )
            rows.append({**labels[-1], **pred[-1]})
    OUT.mkdir(exist_ok=True)
    write(OUT / "truth.jsonl", labels)
    write(OUT / "predictions.jsonl", pred)
    text = f"""# SYNTHETIC • decision logic only

Seed {C["seed"]}. One crossing pedestrian and one approaching motorcycle per {D["exposure"]} seconds. One decision per encounter. Speeds sampled uniformly from {D["speeds"]} m/s. Walking speed uniform over {D["walk_range"]} m/s. Conditions scale Gaussian noise and track loss, not visual weather. The simple rule tests crossing presence and approach. Both rules count one alert at most per encounter. Unknown encounters remain in the denominator. Lead includes measured computation delay. Labels and predictions share geometry so this checks implementation only.

{report(rows)}

{C["confidence_level"]:.0%} intervals use Wilson for recall and encounter bootstrap for rate and lead. Small cells below {C["minimum_cases"]} observations show insufficient data. The real deployment traffic mix is unknown.
"""
    (OUT / "synthetic.md").write_text(text, encoding="utf-8")
    print(text)
    return rows


def movie():
    import av, cv2, numpy as np

    OUT.mkdir(exist_ok=True)
    frames = []
    x0 = D["demo_start"]
    w = D["walk"]
    v = D["speed"]
    r = D["rider_x"]
    b = D["stops"][0]

    def point(x, y):
        return round(450 + x * 53), round(562 - y * 14)

    with av.open(
        str(OUT / "demo.mp4"), "w", options={"movflags": "+faststart"}
    ) as dest:
        s = dest.add_stream("libx264", rate=D["fps"])
        s.cctx.width = 1120
        s.cctx.height = 680
        s.cctx.pix_fmt = "yuv420p"
        for i in range(round((D["start_y"] / v + D["hold_s"]) * D["fps"])):
            start = time.perf_counter()
            t = i / D["fps"]
            x = x0 + w * t
            y = D["start_y"] - v * t
            d = decide(
                y, v, interval(x, w, D["lanes"]), blocked((r, y), (x, 0), bus(b))
            )
            f = np.full((680, 1120, 3), (53, 43, 10), np.uint8)

            def text(st, x, y, size=0.65, color=(242, 248, 240)):
                cv2.putText(f, st, (x, y), 0, size, color, 2, cv2.LINE_AA)

            gold = (78, 198, 255)
            cyan = (255, 220, 94)
            cv2.rectangle(f, (335, 90), (748, 626), (85, 79, 65), -1)
            for j in range(340, 742, 36):
                cv2.rectangle(f, (j, 542), (j + 17, 580), (175, 180, 177), -1)
            for j in D["lanes"]:
                cv2.line(f, point(j, 33), point(j, -4), (203, 193, 167), 2)
            cv2.line(f, point(r, y), point(x, 0), gold if d["blocked"] else cyan, 3)
            cv2.rectangle(f, point(*bus(b)[0]), point(*bus(b)[2]), gold, -1)
            text("BUS", 433, 460, 0.68, (20, 50, 50))
            cv2.circle(f, point(r, y), 13, cyan, -1)
            cv2.circle(f, point(x, 0), 11, (43, 69, 248), -1)
            text("DRISHTI   /   SYNTHETIC REPLAY", 34, 54, 1, gold)
            text("Rider   (cyan)", 35, 155)
            text("Pedestrian   (red)", 35, 193)
            text(f"Time   {t:.2f} s", 35, 269)
            text(f"Speed   {v} m/s", 35, 309)
            text(d["state"], 780, 196, 1, gold)
            if d["state"] == "WARN":
                text("SLOW DOWN", 780, 262, 1.15, gold)
            text("View blocked" if d["blocked"] else "View clear", 780, 333)
            text("NO_ALERT makes no claim about crossing conditions.", 35, 657, 0.58)
            frames.append(
                dict(
                    timestamp=t,
                    rider=[r, y],
                    pedestrian=[x, 0],
                    latency=time.perf_counter() - start,
                    **d,
                )
            )
            for pkt in s.encode(av.VideoFrame.from_ndarray(f, format="bgr24")):
                dest.mux(pkt)
        for pkt in s.encode():
            dest.mux(pkt)
    write(OUT / "demo.jsonl", frames)
    print("SYNTHETIC", len(frames), "frames", sorted({q["state"] for q in frames}))
