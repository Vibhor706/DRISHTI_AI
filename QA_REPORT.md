# Studio verification

Linux x86-64, CPython 3.12.16. See UI_AUDIT.md and docs/screens for visual evidence. Automated checks exercise a prototype. No human trial was timed.

| Test | Observed result |
|---|---|
| Original isolated environment | 16 tests passed |
| Core hardening | 20 tests passed after malformed window and polygon guards |
| Clean clone of 2854afc, without weights | 25 passed in 13.04 s, one Starlette TestClient deprecation warning. Includes T1–T4, missing rider, missing bus, calibration reuse and claims scan |
| Model-free browser | Keyboard demo, playback, What-if, Evidence, reload and Quit passed. Server exited |
| Upload | File picker, separate drag and drop, Unicode name, empty file, unreadable file, portrait MOV, rotated MP4, variable-rate HEVC MKV and AVI exercised |
| Review | Played demo and converted clips. Played blurred MP4. Checked H.264, yuv420p, front-loaded metadata and timestamps. Rotated preview decoded at 270 × 480. Variable-rate sample retained both cadences |
| Workflow | Five polygons, detection only, no detections, cancel, refresh during analysis, second tab, light theme, presentation, tour pause and exit, PNG, CSV, HTML with embedded timeline, independent label and explicit detector prompt exercised |
| Browser audit | 16 axe-core scans, zero serious or critical findings. No main-page console errors, unexpected external browser requests, horizontal page overflow or missing-value strings detected in the scripted run |
| Screen samples | 1366 × 768, 1920 × 1080, 1280 × 720, 768 × 1024 and narrow 683 × 384. Coverage varies by screen |

The UI fixtures are generated patterns, including a black portrait clip. They test the recorded-file pathway, never detector accuracy. Actual CLI timings for two uncalibrated recordings appear separately in RESULTS.md. All those decisions were UNCERTAIN. Model weights and recordings are excluded.

## Reproduction

Run inside a disposable clone. The browser suite clears the dashboard cache when RESET=yes is supplied. It needs Linux, FFmpeg, Node with Playwright, a local axe-core script at /tmp/axe.js or AXE and H.264-capable Chromium at /tmp/browser or CHROME. These development tools are separate from launcher requirements. Use only generated fixtures in this isolated browser test.

```sh
uv venv .venv
uv pip install -r requirements.txt
export PATH="$PWD/.venv/bin:$PATH"
python -m pytest -q
python -m drishti sim
bash qa/clean.sh
bash qa/fixtures.sh
bash qa/browser.sh qa/drop.cjs
```

Run the clean and drop checks before adding verified weights. Then use a fresh disposable workspace with verified weights for the full picker run.

```sh
RESET=yes bash qa/browser.sh
```

For the original benchmarks the commands were python benchmark_clips.py ../../Drishti-Mumbai.webm ../../Ananthapuram-Bus.webm and python report.py. Supply authorised local paths to replicate. No media fetch is performed.

## Boundaries

The installed desktop Chrome process could not start under the environment socket restriction. Playback was exercised using H.264-capable headless Chromium. Desktop Chrome and Edge on Windows remain unverified. No certification of WCAG compliance, multi-GB behaviour, sustained render FPS, human completion time, hardware acceleration, automatic redaction or field performance. The browser exercise did not run the entire tour unattended or score independently labelled road footage. Calibration with test patterns is only a workflow check.

After the clone check, Ctrl+C released the port but printed a traceback. The launcher now catches KeyboardInterrupt. Running python qa/shutdown.py returned loopback HTTP 200 and confirmed normal exit and port release. The final installed environment ran python -m pytest -q with 25 passed and one warning in 17.06 s.

## Follow-up verification

Two new session cleanup tests failed before implementation and then passed. The installed Python suite passed 27 tests with one deprecation warning. Re-ran the file drop, blind label and model gate test in a disposable clone and verified the working MP4 was removed at shutdown. The previous 16 browser accessibility scans predate the optional retention checkbox.

The offline check_setup.py verified imports, versions, ONNX providers and a real H.264 encode on Linux. A uv pip install dry run with --only-binary :all: --python-platform x86_64-pc-windows-msvc and --python-version 3.12 or 3.13 resolved 74 packages for each target. No Windows process was run.

## Reproducing the pitch recording

From an empty disposable clone with the browser testing prerequisites above, run the following. The capture script refuses a workspace listing personal recordings. The assembly step uses Pillow, Matplotlib's DejaVu fonts and PyAV. The result is a silent, edited sequence of actual browser screenshots, with slow playback for readability. Processing timings vary.

```sh
bash qa/browser.sh qa/capture.cjs
python qa/render.py
```

The capture produced 97 screen images. FFmpeg decoded the complete exported H.264 yuv420p file. FFprobe reported 1800 frames over 90 seconds.
