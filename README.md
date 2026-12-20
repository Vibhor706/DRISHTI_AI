# Drishti • local crossing research prototype

Road Safety Hackathon 2027, Theme 2. One proposed crossing near KIET, Ghaziabad. A stopped bus may obstruct sight between a motorcyclist and a walking student. Drishti tests sight obstruction and overlapping occupancy separately, then replays unchanged tracks with the stop moved.

## Before presenting

Open preview/Drishti-Demo.mp4 for the 90-second captioned walkthrough. It is a silent, edited replay of the running synthetic example. Keep this file available offline. The actual dashboard remains interactive.

## Judge quick start

1. Extract the whole archive into a writable folder. Use 64-bit Python 3.12 with pip and Chrome or Edge. On Windows double-click **start.bat**. On Linux use **sh start.sh**. Allow internet for the first package install. The launcher creates .venv and opens a private loopback port. Keep the console open.
2. Click **Run built-in demo (SYNTHETIC)**. No detector, recording or network is needed after installation. Press P to enlarge the presentation. The guided tour is an alternative.
3. In **Review**, press Play. Pause on WARN and inspect the sight line and the two time windows. NO_ALERT is not a safety claim. UNCERTAIN withholds a decision.
4. Click **Test a new stop**. Move the slider and compare visibility and walking distance. Paths stay fixed. This is an illustration for engineering review.
5. Open **Evidence**. Compare missed hidden conflicts with false alerts, then export the HTML report. Use Quit or console Ctrl+C when finished. Closing a tab alone leaves the local service available for refresh.

![Review](docs/screens/review.png)

## Using an authorised recording

Confirm site permission and retention rules first. Use de-identified local footage with faces and plates already obscured. Choose a file or drop it on Upload. Choosing a recording creates a readable local preview and thumbnail in .local. By default Quit removes both, the generated privacy video and the original filename. Select the same file again to rebuild its preview and recover its analysis by file hash. Leave the retention checkbox off unless approved. A browser tab closing does not quit the server. A crash can leave working files until the next startup. The temporary upload is deleted after conversion. Clear all data removes the dashboard cache, including reviews and calibration. It leaves originals, exported files, CLI outputs, weights and logs alone. Cache expiry is checked on startup after the configured retention period, measured from directory modification. Manually clear after a session. Never post the working folder.

Choose a clear frame. Measure a real rectangle. Start with the near left ground corner, continue across, then upstream, then back across. Input measured dimensions. Check scale against an extra known distance. Draw four corners each for lane, occupied stop footprint, rider approach and pedestrian approach in perimeter order. A small four-point fit error cannot certify measurements. Reuse only for identical camera, lens, framing and alignment. Skip opens detection only. An occluded or missing participant can leave no usable What-if segment.

Choose a quality preset and start analysis. For first use of real video install the detector explicitly below. The rolling estimate uses processed frames. The preview is muted H.264 and caps width at 1280 pixels. Presets resize before the fixed detector input. A lower setting may lose small objects. Arrow keys step frames while focus is on the workspace, J and K jump between events. Privacy view obscures playback. Inspect blurred exports manually before sharing. The report embeds a track timeline without source imagery.

For blinded review use Independent review from calibration before opening results. Use one encounter per recording and a separate reviewer. Only enter visibility if independently verifiable. Choose disjoint calendar days for tuning and test. Reviewed test results span eligible calibrated files in this workspace. Collect multiple reviewers separately and adjudicate before entering a final label.

If setup fails open Check-Setup.bat and read setup.log and studio.log. The local diagnostic checks versions, imports, ONNX providers and the encoder without downloading anything. Check free space, a writable path and Python version. The Windows launcher also tries 3.13, which needs a local smoke test. On Linux install the desktop libraries required by OpenCV and Tk for the optional click tool. The package includes Git history in history.bundle. Git is optional.

## Optional computer vision

Confirm permission and retention rules before opening or recording any footage. No footage is downloaded. Review the [YOLOX repository and Apache 2.0 licence](https://github.com/Megvii-BaseDetection/YOLOX) and release terms. Double-click MODEL.bat after initial setup, or run get_model.py with the environment Python. It checks the SHA-256 of [the official weights](https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx). If automatic download fails, put the official file named yolox_tiny.onnx alongside this README and rerun the verifier.

Use local video, a camera index or a trusted RTSP source. Avoid embedding secrets in command history. The model and app then work offline for local files. Shadow mode writes decisions without a sign. Live-sim renders a virtual sign only. Camera sources are CLI only. The CLI live-sim window closes with Esc.

## CLI

Run from the project root with the environment Python. On Windows replace python with .venv\Scripts\python.exe when the environment is inactive.

| Command | Purpose |
|---|---|
| python -m pytest -q | Regression and UI tests |
| python -m drishti sim | Seeded evaluation, annotated MP4, sweep and plot |
| python -m drishti whatif | Geometry sweep only |
| python -m drishti app | Local dashboard |
| python -m drishti calibrate --source CLIP | Interactive calibration |
| python -m drishti run --source CLIP | Silent processing and benchmark |
| python -m drishti run --source CLIP --mode live-sim | Temporary overlays |
| python -m drishti label | Separate blinded review tool |
| python -m drishti eval | Regenerate synthetic comparison |
| python -m drishti eval --manifest manifest.csv --labels reviews.csv --split test | Held-out evaluation |
| python report.py | Rebuild RESULTS.md using current outputs |

CLIP stands for an authorized path. Replace it with a quoted filename. Use --site to specify alternate site JSON for calibration and processing. The CLI uses site.json. The dashboard stores its own calibration per recording. Never transfer calibration between different views. The synthetic scenario uses a generated stationary visibility sweep and a separate moving example. See config.yaml for all demo choices. No stopping model is included.

## CLI survey and review

Use an elevated fixed camera. With the first frame open, select at least four well-separated, noncollinear ground landmarks. Enter x,y in metres. x increases across the road. The rider follows decreasing y toward the crossing at y=0. Click Next. Trace each polygon in perimeter order with at least four clicks, then Next. The order is rider lane, entire pedestrian crossing including approaches, occupied bus footprint on the ground, rider approach visibility region and walker approach visibility region. Use surveyed geometry, not roof corners. The console reports RMS in metres. Recheck against additional measured landmarks and inspect camera alignment before each run. No valid survey means no metric decision.

Live runs overwrite out/events.jsonl, out/paths.jsonl and out/benchmark.json. Archive each encounter in a separate local folder before processing the next. Keep the site file aligned with its paths. Events include the two decisions, latency in seconds, capture timestamp, randomly assigned IDs, speed in m/s, occupancy interval, padding and cumulative crossing count where available. Paths store only random ID, class, timestamp and x/y in metres. During synthetic evaluation, out/truth.jsonl and out/predictions.jsonl are separate.

For independent review, prepare one encounter per clip. Reviewers use label mode in separate workspaces without opening predictions. Mark the first rider-eye visibility time only if independently defensible. Leave it empty otherwise. Have a separate reviewer adjudicate conflicts. Record all encounters, including negative clips. The review file has columns clip,truth,visible,duration. Truth is hidden, visible or none. Times are seconds. Create manifest.csv with columns clip,day,condition,split,video,events. Use a unique clip ID, ISO calendar day, daylight/rain/darkness, tuning/test, and relative paths to the recording and the matching events.jsonl. Freeze settings after tuning and before test. The evaluator checks day overlap and exact duplicate files. Screen for near duplicates manually. Full-stream multiple-event assignment needs further work.

## Evidence and credits

Read RESULTS.md, MODEL_CARD.md, KNOWN_GAPS.md and LIMITATIONS.md before pitching. benchmark_clips.py accepts local filenames and forces uncalibrated benchmarking. The shipped benchmark used existing clips only. For replication obtain them yourself under their respective terms.

- [Nicolas Vigier, Street in Mumbai (video) 02](https://commons.wikimedia.org/wiki/File:Street_in_Mumbai_(video)_02.webm), CC0 1.0. The tested excerpt spans 01:00–01:12, muted, transcoded to 20 fps.
- [Yathra Visheshangal, A man boarding a moving bus](https://commons.wikimedia.org/wiki/File:A_man_boarding_a_moving_bus.webm), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), unchanged.
- [FHWA crash mechanism, chapter 3](https://www.fhwa.dot.gov/publications/research/safety/04100/03.cfm). The scenario is illustrative, not local incidence evidence.
- YOLOX by Megvii, pretrained on [COCO](https://cocodataset.org/), and [Roboflow Trackers ByteTrack](https://github.com/roboflow/trackers) use Apache 2.0 repository licences. Some other YOLO implementations such as Ultralytics offer AGPL-3.0 or enterprise licensing. This project does not install them. Recheck model, dataset and redistribution terms for your use.
- Runtime dependencies and licence notices are described in DEPENDENCIES.md. PyTorch is unnecessary for this ONNX inference path. No paid service. No field footage or model weights included.
- Built with OpenAI ChatGPT/Codex assistance. Review, adapt, understand and disclose assistance under the hackathon rules. No official KIET partnership or deployment implied.
