# Baseline • Streamlit

Fresh isolated Python 3.12 environment, original requirements, 16 tests passed. Launched on loopback, inspected both input states in Chromium at 1366×768. No uncaught page or console errors observed in this limited path.

![Original](docs/screens/before.png)
![Input](docs/screens/before-recorded.png)

## P0

- Local path, camera index and RTSP share a text box. No desktop file picker. No validation until processing.
- No integrated calibration. A missing site and missing model make the primary user journey hard to discover.
- Blocking Streamlit run has no reliable cancellation or recovery checkpoint. Subsequent runs replace earlier results.
- Recorded files sit under a live heading. No playback with time-aligned outcomes and no clearly distinct detection-only workspace.

## P1

- Large top margin, framework chrome and stacked controls push playback and the processing button below the fold. No sticky controls.
- Changing input resets transient state. No media compatibility conversion, byte progress, upload limit or cache.
- Decision rows crowd the replay. No jumping to events, no layer switches, explanation, synchronised plan or privacy filter.
- Assumes the global site still corresponds to the last logged paths. Separate reviewer workflow and no direct reporting controls.
- Small uppercase selector labels, low visual hierarchy, no presentation mode. No automated contrast coverage at baseline.

## P2

Generic toolbar, technical mode names and text path examples distract from the crossing. No guided walk-through, theme switch, shortcuts or design reference. No measured baseline crash or overflow beyond the observed fold issues.
