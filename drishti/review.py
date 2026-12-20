from . import C, OUT
from .eval import report, estimate
import csv, json, hashlib
from pathlib import Path
from datetime import date


def read(p):
    with Path(p).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def manifest(p):
    rows = read(p)
    seen = set()
    clips = set()
    days = {}
    for r in rows:
        day = date.fromisoformat(r["day"])
        part = r["split"]
        if part not in ["test", "tuning"] or days.setdefault(day, part) != part:
            raise ValueError("Day leakage")
        if r["clip"] in clips or r["condition"] not in C["demo"]["condition_noise"]:
            raise ValueError("Duplicate clip or invalid condition")
        clips.add(r["clip"])
        path = p.parent / r["video"]
        with path.open("rb") as f:
            key = hashlib.file_digest(f, "sha256").hexdigest()
        if key in seen:
            raise ValueError("Duplicate video")
        seen.add(key)
    return rows


def evaluate(p, labels, part):
    if not labels:
        raise ValueError("Supply independent --labels")
    known = read(labels)
    by = {l["clip"]: l for l in known}
    if len(by) != len(known):
        raise ValueError("Adjudicate duplicate reviews before evaluation")
    out = []
    delays = []
    speeds = []
    for r in manifest(p):
        if r["split"] != part:
            continue
        label = by[r["clip"]]
        if label["truth"] not in ["none", "hidden", "visible"]:
            raise ValueError("Invalid review")
        data = list(map(json.loads, (p.parent / r["events"]).read_text(encoding="utf-8").splitlines()))
        if not data:
            raise ValueError("Empty predictions")
        duration = float(label["duration"])
        if not duration > 0:
            raise ValueError("Exposure must be positive")

        def first(k):
            return next(
                (e["timestamp"] + e["latency"] for e in data if e[k] == "WARN"), None
            )

        out.append(
            dict(
                condition=r["condition"],
                truth=label["truth"],
                duration=duration,
                visible=float(label["visible"]) if label["visible"] else None,
                simple=first("simple"),
                drishti=first("state"),
                unknown=any(e["state"] == "UNCERTAIN" for e in data),
            )
        )
        delays.extend(e["latency"] * 1000 for e in data)
        perf = p.parent / r["events"]
        perf = perf.with_name("benchmark.json")
        if perf.exists():
            speeds.append(json.loads(perf.read_text(encoding="utf-8"))["fps"])
    text = (
        f"# REAL-VIDEO • {part} encounters\n\n"
        + report(out)
        + "\n\nMedian frame ms "
        + estimate(delays)
        + " • median clip FPS "
        + estimate(speeds)
    )
    for cond in C["demo"]["condition_noise"]:
        hidden = [r for r in out if r["truth"] == "hidden" and r["condition"] == cond]
        if (
            hidden
            and sum(r["drishti"] != None for r in hidden) / len(hidden)
            > C["leak_check"]
        ):
            text += (
                "\n\n"
                + cond
                + ": high recall flag. Exact duplicate and day checks passed. Hold result for near-duplicate, label and tuning-history audit."
            )
    OUT.mkdir(exist_ok=True)
    (OUT / "real.md").write_text(text,encoding="utf-8")
    print(text)
