from . import C
import numpy as np
from statistics import NormalDist


def estimate(a, kind="median", weights=None):
    if len(a) < C["minimum_cases"]:
        return "insufficient data"
    a = np.array(a, float)
    if kind == "rate":
        weights = np.array(weights)
        f = lambda i: a[i].sum(axis=-1) * 3600 / weights[i].sum(axis=-1)
    else:
        f = lambda i: np.median(a[i], axis=-1)
    ix = np.random.default_rng(C["seed"]).integers(
        len(a), size=(C["bootstrap"], len(a))
    )
    alpha = (1 - C["confidence_level"]) / 2
    lo, hi = np.quantile(f(ix), [alpha, 1 - alpha])
    return f"{f(np.arange(len(a))):.3f} [{lo:.3f}, {hi:.3f}]"


def report(rows):
    lines = [
        "Condition | Rule | Encounters | Unknown | False alerts/h | Hidden misses / hidden | Hidden recall | Median lead (s)",
        "---|---|---|---|---|---|---|---",
    ]
    for weather in C["demo"]["condition_noise"]:
        rs = [r for r in rows if r["condition"] == weather]
        for key in ["simple", "drishti"]:
            truth = [r for r in rs if r["truth"] == "hidden"]
            misses = sum(r[key] is None for r in truth)
            lead = [
                r["visible"] - r[key]
                for r in truth
                if r[key] != None and r["visible"] != None
            ]
            false = [int(r["truth"] == "none" and r[key] != None) for r in rs]
            n = len(truth)
            rec = "insufficient data"
            if n >= C["minimum_cases"]:
                p = 1 - misses / n
                z = NormalDist().inv_cdf((1 + C["confidence_level"]) / 2)
                mid = (p + z * z / (2 * n)) / (1 + z * z / n)
                e = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
                rec = f"{p:.3f} [{mid - e:.3f}, {mid + e:.3f}]"
            lines.append(
                f"{weather} | {key} | {len(rs)} | {sum(r['unknown'] for r in rs)} | {estimate(false, 'rate', [r['duration'] for r in rs])} | {misses}/{n} | {rec} | {estimate(lead)}"
            )
    return "\n".join(lines)
