import csv
from . import D, OUT
from .geometry import blocked, bus, visibility


def replay(samples, poly):
    # Earliest clear sample after the last obstruction, for one uninterrupted pair.
    if not samples:
        return None
    for i in range(len(samples) - 1, -1, -1):
        t, r, p = samples[i]
        if blocked(r, p, poly):
            return samples[i + 1][0] if i + 1 < len(samples) else None
    return samples[0][0]


def sweep():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    OUT.mkdir(exist_ok=True)
    rows = []
    for b in range(D["sweep"][0], D["sweep"][1] + 1):
        d = visibility(bus(b), D["distance"], D["rider_x"])
        rows.append((b, d, d / D["speed"], b - D["stops"][0]))
    with (OUT / "setbacks.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["setback_m", "visible_m", "seconds", "walking_change_m_review"])
        w.writerows(rows)
    x, y, t, w = zip(*rows)
    fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    ax.plot(x, t, color="#08766b", lw=3)
    for b in D["stops"]:
        v = t[x.index(b)]
        ax.scatter(b, v, color="#b33612", s=75, zorder=4)
        ax.annotate(
            f"{b} m    {v:.3f} s", (b, v), xytext=(5, 12), textcoords="offset points"
        )
    ax.set(
        title="SYNTHETIC   /   Visibility before the crossing",
        xlabel="Bus setback (m)   •   Review added walking distance with engineer",
        ylabel="Time in view (s)",
    )
    ax.grid(alpha=0.2)
    fig.savefig(OUT / "visibility.png", dpi=140)
    plt.close(fig)
    a, b = D["stops"]
    print(
        f"SYNTHETIC {t[x.index(b)] - t[x.index(a)]:+.3f} s, walk {b - a:+} m (engineer review)"
    )
