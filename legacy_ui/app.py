from pathlib import Path
import sys, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
from drishti import ROOT, OUT, D, C
from drishti.whatif import replay, bus
from drishti.sim import movie, generate
from drishti.whatif import sweep

st.set_page_config(page_title="Drishti | Crossing lab", layout="wide")
st.title("Drishti  /  Crossing lab")
st.caption("THEME 2     •     KIET, Ghaziabad     /     Proposed pilot")
st.warning(
    "NO_ALERT does not mean that a crossing is free of danger. Simulation only. No physical sign."
)
live, eng, metrics = st.tabs(["Live monitor", "Engineer replay", "Evaluation"])
with live:
    source = st.radio("Data", ["SYNTHETIC", "REAL-VIDEO"], horizontal=True)
    if source == "SYNTHETIC":
        if st.button("Generate local demo", type="primary"):
            movie()
            sweep()
            generate()
        if (OUT / "demo.mp4").exists():
            a, b = st.columns([2, 1])
            a.video(str(OUT / "demo.mp4"))
            events = [
                json.loads(i) for i in (OUT / "demo.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            b.subheader("Decision log")
            b.dataframe(
                [{k: e[k] for k in ("timestamp", "state", "eta")} for e in events],
                hide_index=True,
            )
        else:
            st.info("Generate the demo first. No camera or model required.")
    else:
        st.write(
            "Local source only. Confirm permission, retention rules and camera alignment. No recording."
        )
        path = st.text_input("Local video path, camera index or trusted RTSP URL")
        mode = st.radio("Mode", ["shadow", "live-sim"], horizontal=True)
        n = st.number_input("Frame limit", min_value=1, value=150)
        consent = st.checkbox(
            "I have permission and have checked the site configuration"
        )
        if st.button("Process locally", disabled=not (path and consent)):
            from drishti.pipeline import run

            a, b = st.columns([2, 1])
            preview = a.empty()
            status = b.empty()
            history = []

            def show(f, d):
                preview.image(f, channels="BGR")
                history.append(
                    {
                        k: d.get(k)
                        for k in [
                            "timestamp",
                            "state",
                            "reason",
                            "eta",
                            "speed",
                            "latency",
                        ]
                    }
                )
                if mode == "live-sim":
                    status.dataframe(history[-10:], hide_index=True)

            try:
                result = run(path.strip('"'), mode=mode, limit=n, callback=show)
                st.json(result)
                st.dataframe(history, hide_index=True)
            except Exception as exc:
                st.error(
                    "Check the model, calibration and source. " + type(exc).__name__
                )
with eng:
    use = st.radio("Path source", ["SYNTHETIC", "REAL-VIDEO"], horizontal=True)
    b = st.slider("Proposed setback (m)", *D["sweep"], D["stops"][1])
    samples = []
    base = D["stops"][0]
    poly = bus(base)
    if use == "SYNTHETIC" and (OUT / "demo.jsonl").exists():
        for e in map(json.loads, (OUT / "demo.jsonl").read_text(encoding="utf-8").splitlines()):
            if e["rider"][1] >= 0:
                samples.append((e["timestamp"], e["rider"], e["pedestrian"]))
    elif (
        use == "REAL-VIDEO"
        and (OUT / "paths.jsonl").exists()
        and (ROOT / "site.json").exists()
    ):
        from drishti.calibrate import validate, project

        site = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
        h, _ = validate(site)
        poly = [project(h, p) for p in site["stop"]]
        base = min(y for x, y in poly)
        points = {
            (p["timestamp"], p["id"]): [p["x"], p["y"]]
            for p in map(json.loads, (OUT / "paths.jsonl").read_text(encoding="utf-8").splitlines())
        }
        groups = []
        last = None
        for e in map(json.loads, (OUT / "events.jsonl").read_text(encoding="utf-8").splitlines()):
            if e["state"] == "UNCERTAIN" or e["eta"] < 0:
                last = None
                continue
            pair = e["rider"], e["pedestrian"]
            t = e["timestamp"]
            if last != pair:
                groups.append([])
            last = pair
            groups[-1].append((t, points[t, pair[0]], points[t, pair[1]]))
        if groups:
            samples = groups[st.selectbox("Continuous encounter", range(len(groups)))]
    if samples:
        move = [(x, y + b - base) for x, y in poly]
        orig = replay(samples, poly)
        alt = replay(samples, move)
        st.write(
            f"Baseline {base:.2f} m. Proposed {b} m. Direct walking change {b - base:+.2f} m. Engineer review required."
        )
        if orig is None or alt is None:
            st.info("Visibility unresolved in this segment")
        else:
            st.metric(
                "Earlier sustained visibility in observed segment",
                f"{orig - alt:+.3f} s",
            )
        import matplotlib.pyplot as plt

        i = (
            st.slider("Replay sample", 0, len(samples) - 1, 0)
            if len(samples) > 1
            else 0
        )
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
        for ax, q, name in zip(axes, [poly, move], ["Current stop", "Proposed stop"]):
            ax.fill(*zip(*q), color="#ffbd49")
            for role, color in [(1, "#12665e"), (2, "#c43d22")]:
                ax.plot(*zip(*(s[role] for s in samples)), color=color)
                ax.scatter(*samples[i][role], color=color)
            ax.plot(*zip(*samples[i][1:]), "k--")
            ax.set(title=name, xlabel="Across road (m)", ylabel="Upstream (m)")
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.info(
            "No continuous calibrated pair. Generate the synthetic demo or collect a valid segment."
        )
    if use == "SYNTHETIC" and (OUT / "visibility.png").exists():
        st.caption("Separate stationary pedestrian benchmark")
        st.image(str(OUT / "visibility.png"))
with metrics:
    for file in ["synthetic.md", "real.md"]:
        if (OUT / file).exists():
            st.markdown((OUT / file).read_text(encoding="utf-8"))
        else:
            st.info(file.split(".")[0] + " • insufficient data")
    if (OUT / "benchmark.json").exists():
        st.json(json.loads((OUT / "benchmark.json").read_text(encoding="utf-8")))

with metrics:
    if (ROOT / "RESULTS.md").exists():
        with st.expander("Packaged benchmark • development machine"):
            st.markdown((ROOT / "RESULTS.md").read_text(encoding="utf-8"))
