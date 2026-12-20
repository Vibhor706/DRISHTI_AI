import streamlit as st
from pathlib import Path
import cv2, csv

st.title("Independent encounter review")
st.write(
    "Review one encounter per clip before opening any model predictions. Confirm permission and retention rules."
)
path = st.text_input("Local clip path")
name = st.text_input("Anonymous clip ID")
if path and Path(path).is_file():
    cap = cv2.VideoCapture(path)
    n = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if n > 1 and fps > 0:
        i = st.slider("Inspect frame", 0, n - 1)
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, f = cap.read()
        if ok:
            st.image(f, channels="BGR")
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            st.write(f"Clip timestamp {t:.4f} s")
            if st.button("Mark first direct visibility"):
                st.session_state[path] = t
            vis = st.session_state.get(path, "")
            st.write("First visibility (s)", vis)
            kind = st.radio("Conflict", ["none", "visible", "hidden"], index=None)
            seconds = st.number_input(
                "Exposure seconds (verify for variable frame rate)", value=n / fps
            )
            if st.button(
                "Save independent label", disabled=not (name and kind and seconds > 0)
            ):
                target = Path("reviews.csv")
                header = not target.exists()
                with target.open("a", newline="") as file:
                    w = csv.writer(file)
                    if header:
                        w.writerow(["clip", "truth", "visible", "duration"])
                    w.writerow([name, kind, vis, seconds])
                st.success("Label saved locally")
    cap.release()
