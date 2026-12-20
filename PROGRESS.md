# Development log

- M1 Geometry and alerts. python -m pytest -q --disable-warnings — 4 passed, 1 warning in 0.21s
- M2 Numerical sweep and sampled replay. python -m pytest -q --disable-warnings — 5 passed, 1 warning in 0.23s
- M3 Synthetic evaluation and annotated demo. python -m pytest -q --disable-warnings — 6 passed, 1 warning in 0.89s
- M4 Homography YOLOX and ByteTrack pipeline. python -m pytest -q --disable-warnings — 8 passed, 1 warning in 2.50s
- M5 Camera and coverage checks. python -m pytest -q --disable-warnings — 9 passed, 1 warning in 3.24s
- M6 Local CLI and Streamlit workspace. python -m pytest -q --disable-warnings — 10 passed, 1 warning in 8.79s
- M7 Blinded review and clip evaluation. python -m pytest -q --disable-warnings — 12 passed, 1 warning in 6.19s
- M8 Documented conditional training gate. python -m pytest -q --disable-warnings — 12 passed, 1 warning in 6.52s

## Reproduction record

- M1 first test import failed before implementation. The extra geometry oracle used the complementary fraction and failed. Correcting it to use the bus edge coordinate fixed the extension without changing the numerical solver.
- M2 ran python -c "from drishti.whatif import sweep; sweep()". SYNTHETIC +1.333 s and +10 m of walking.
- M3 ran python -c 'from drishti.sim import generate,movie;generate();movie()'. SYNTHETIC 60 frames. No field inference.
- M4/M5 ran python benchmark_clips.py ../../Drishti-Mumbai.webm ../../Ananthapuram-Bus.webm. Initial uncalibrated fallback skipped tracking. Repeated the full files after adding uncalibrated ByteTrack, with output in RESULTS.md. Camera and lens tests use generated arrays.
- M6 first Streamlit test used an incorrect relative path. Corrected it to resolve from tests/. Ran python -m drishti sim and AppTest.
- M7 checked blind app startup, split rejection and small-sample handling. No independent real labels.
- M8 gated. No training attempted.
- M9 used an isolated CPython 3.12 environment. Replaced deprecated PyAV stream properties. Tested checksum verification with python get_model.py and generated RESULTS.md with python report.py. Selected tested versions after checking PyPI stable releases and individual Windows wheel listings. Windows itself has not been executed.
- M9 Launchers docs benchmark and reproducibility. python -m pytest -q --disable-warnings — 16 passed in 5.23s

## Studio handoff
A and B captured the legacy baseline and added property tests. C replaced the launcher and implemented the dashboard. D and E verified playback, corrected selection and dimension controls, invalidated stale results, checked blind labelling and fixed interrupt handling. See QA_REPORT.md for commands and measured outcomes. Next run start.bat on a clean Windows account, use the built-in scenario, then test a permitted pre-redacted clip in Chrome and Edge. Time setup and calibration separately. Check scaling and peak memory with a long recording. Secure engineering review and independent day-split labels before field claims.

## Follow-up
Session previews now default to removal on exit. Explicit retention remains available for authorised de-identified clips. Verify the two modes on the target Windows account. Run Check-Setup.bat before travelling to the venue. The synthetic screen replay is in preview/Drishti-Demo.mp4 in the distribution. Reproduction and tests are in QA_REPORT.md.
