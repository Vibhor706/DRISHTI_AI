# Outstanding validation

No local hardware benchmark or independently labelled site data.
- M1 assumes parallel straight approaches. Initial extended test used the wrong corner ratio, corrected against similar triangles.
- M2 compares direct walking distance only. Replay uses sample resolution.
- M3 one decision per encounter. Weather is a noise model only.
- M4 only one unambiguous pair and a bus in a surveyed stop. Raw recording deliberately disabled. GUI clicks require a desktop.
- M5 in-memory static references reset on restart. Operator must verify camera before every run.
- M6 finite streaming batches. Hardware GUI and browser rendering on Windows unverified.
- M7 requires one encounter per file and adjudicated labels. Manual near-duplicate audit still necessary.
- M8 deferred. No permitted labelled frames, GPU inventory or detector quality metrics.
- Desktop GUI, Windows launcher, GPU provider, webcam and RTSP require separate device checks. See LIMITATIONS.md.

## Studio revision

The earlier M6 notes describe the archived UI. Studio is the default. Windows, desktop Chrome/Edge, CUDA, long sessions, 4 GB memory use, true 200% browser zoom, sustained display rate and independent user timings remain unverified. One active process per folder. Closing a tab leaves the service running. Quit explicitly. Hindi and a shortcuts overlay are deferred. Cameras use the CLI. No automatic face or plate identification. Use pre-redacted files only. Dashboard previews and labels expire together, so keep an authorised, separate source of record. For labelled analysis use the independent workflow on disjoint days. See QA_REPORT.md.
