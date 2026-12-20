# Drishti Studio • interface audit

## Scope and assumptions

The old build and ranked findings are in [AUDIT_BEFORE.md](AUDIT_BEFORE.md). The target is a single presenter on a private PC, one running server per folder, a fixed camera, a measured flat rectangle and one encounter per reviewed recording. The browser receives only loopback assets. Opening a recording explicitly creates a readable working preview. For the earlier privacy constraint, admit only previously de-identified clips. This build has no capture or recording mode.

The six steps share a static HTML/CSS/ES module client, FastAPI and the existing Python monitor. No runtime JavaScript dependencies, network fonts or external icons. SVG drawings are original. Themes share a system font, 44 px primary controls and distinct labels for states. The style reference at /styleguide is a component sample, not a full interaction specification. The stop comparison uses the footnote “Illustrative calculation. This does not establish a stopping distance.” This preserves the requested meaning while avoiding the prohibited reassurance term.

## Screens

| Original | Revised |
|---|---|
| ![Old start](docs/screens/before.png) | ![New start](docs/screens/home.png) |
| ![Path input](docs/screens/before-recorded.png) | ![Review](docs/screens/review.png) |

[Styleguide](docs/screens/guide.png) · [Calibration](docs/screens/calibrate.png) · [Analysis](docs/screens/analyse.png) · [Detection only](docs/screens/no-detections.png) · [Replay](docs/screens/whatif.png) · [Evidence](docs/screens/evidence.png) · [Tablet](docs/screens/tablet-review.png) · [Light](docs/screens/projector.png)

## Findings and iterations

1. **P0 navigation and playback.** Replaced the text path form, blocking processing and ambiguous camera wording. Added a local file chooser, streamed uploads, byte progress, H.264 conversion, job cancellation and restartable access to completed results. A demo-to-review smoke run exposed a malformed SVG and a narrow heading. Repaired markup and flex sizing.
2. **P1 presentation.** Screenshot inspection showed a visible skip link over scrolled content, clipped input text, a curve made of vertical marks, and a confusing green rider legend. Hid the skip link until focused, changed the rider to cyan, fixed the preceding graph coordinate and gave form controls room. Checked playback of the exported video and a rotated fixture.
3. **P0 form regression.** A subsequent browser pass reached four corners with empty dimensions. Replaced native spin boxes with decimal entry and retained server validation. Asserted the actual values before the pointer sequence. Native dropdown text was still clipped. A visible caption now mirrors each native selector. The browser test advanced through all five polygons. Added a test for camera setup reuse after finding a duplicated size argument. Changed geometry invalidates old results.
4. **P1 evidence and recovery.** Added an embedded anonymous timeline to HTML, excluded progress thumbnails from job checkpoints, tested held-out day separation and added model-free keyboard smoke coverage. The evidence report distinguishes the demonstration, unlabelled clips and reviewed recordings.

## Two perspectives

**Judge.** The largest risk is treating a synthetic sign or a good geometric fit as proof of road performance. The demo is marked throughout. The fit text asks for an independent scale check. Review separates occlusion from occupancy. The benchmark retains missed encounters. Changing the bus does not change the two paths. The slider compares time to the last usable approach sample. A broken segment is not an observation of actual visibility. The engineer must also assess pedestrian access.

**First-time presenter.** The shortest route is a clearly labelled built-in scenario. No model setup, calibration or file path is required. The first useful question in Review is why a warning appeared. Follow the primary action to the setback and evidence rather than navigating settings. Detection-only mode explains why no warning appears. Use the CLI for cameras. No novice was timed. English only, no Hindi proof-reading required.

## Residual limits

See [QA_REPORT.md](QA_REPORT.md) for the actual environment. Keyboard automation is partial and automated checks cannot establish accessibility conformance. Long screens scroll vertically and tables scroll inside their region. Real multi-GB memory use, long recordings, daylight projector readability, browser zoom and device timing require local trials. Hardware permission and independent site evidence remain outside this build.
