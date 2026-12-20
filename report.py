from drishti import OUT, ROOT
import json

text = (OUT / "synthetic.md").read_text(encoding="utf-8")
text += "\n## REAL-VIDEO • end-to-end uncalibrated file path\n\nIncludes decoding, YOLOX, ByteTrack, role matching and calibration rejection. No display. A frame count is not a count of unique road users. This run does not measure calibrated prediction quality.\n\n"
for f in sorted(OUT.glob("clip*/benchmark.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    text += f"- {f.parent.name}: {d['backend']}, {d['frames']} frames at {d['fps']:.2f} FPS. Mean processing {d['mean_ms']:.1f} ms, p95 {d['p95_ms']:.1f} ms. Decisions {d['states']}.\n"
text += "\nOnly benchmark folders present on the machine running this report are listed. The shipped report used the development Linux CPU, clip0 Mumbai and clip1 Ananthapuram. Local timings must be measured separately. Latency starts before frame read and ends at decision preparation. Network buffering, display and human response are excluded.\n\nREAL-VIDEO labelled outcomes, all conditions and detector classes: insufficient data.\n"
if (OUT / "real.md").exists():
    text += (OUT / "real.md").read_text(encoding="utf-8")
(ROOT / "RESULTS.md").write_text(text,encoding="utf-8")
