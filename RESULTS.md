# SYNTHETIC • decision logic only

Seed 2027. One crossing pedestrian and one approaching motorcycle per 10 seconds. One decision per encounter. Speeds sampled uniformly from [9, 12, 15, 18] m/s. Walking speed uniform over [0.6, 2.0] m/s. Conditions scale Gaussian noise and track loss, not visual weather. The simple rule tests crossing presence and approach. Both rules count one alert at most per encounter. Unknown encounters remain in the denominator. Lead includes measured computation delay. Labels and predictions share geometry so this checks implementation only.

Condition | Rule | Encounters | Unknown | False alerts/h | Hidden misses / hidden | Hidden recall | Median lead (s)
---|---|---|---|---|---|---|---
daylight | simple | 120 | 12 | 240.000 [210.000, 270.000] | 0/12 | 1.000 [0.758, 1.000] | 0.681 [0.217, 1.004]
daylight | drishti | 120 | 12 | 57.000 [36.000, 81.000] | 2/12 | 0.833 [0.552, 0.953] | 0.681 [0.241, 1.242]
rain | simple | 120 | 25 | 207.000 [177.000, 240.000] | 2/11 | 0.818 [0.523, 0.949] | 0.367 [0.258, 0.887]
rain | drishti | 120 | 25 | 27.000 [12.000, 48.000] | 5/11 | 0.545 [0.280, 0.787] | 0.508 [0.311, 1.059]
darkness | simple | 120 | 20 | 201.000 [171.000, 231.000] | 2/20 | 0.900 [0.699, 0.972] | 0.725 [0.549, 1.316]
darkness | drishti | 120 | 20 | 36.000 [18.000, 57.000] | 10/20 | 0.500 [0.299, 0.701] | 0.712 [0.493, 1.341]

95% intervals use Wilson for recall and encounter bootstrap for rate and lead. Small cells below 5 observations show insufficient data. The real deployment traffic mix is unknown.

## REAL-VIDEO • end-to-end uncalibrated file path

Includes decoding, YOLOX, ByteTrack, role matching and calibration rejection. No display. A frame count is not a count of unique road users. This run does not measure calibrated prediction quality.

- clip0: CPUExecutionProvider, 240 frames at 12.28 FPS. Mean processing 81.3 ms, p95 145.2 ms. Decisions {'UNCERTAIN': 240}.
- clip1: CPUExecutionProvider, 182 frames at 13.21 FPS. Mean processing 75.5 ms, p95 96.9 ms. Decisions {'UNCERTAIN': 182}.

Only benchmark folders present on the machine running this report are listed. The shipped report used the development Linux CPU, clip0 Mumbai and clip1 Ananthapuram. Local timings must be measured separately. Latency starts before frame read and ends at decision preparation. Network buffering, display and human response are excluded.

REAL-VIDEO labelled outcomes, all conditions and detector classes: insufficient data.
