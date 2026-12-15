# Incident report INC-0001

- Device: **ROBOT-007** (SYNTHETIC telemetry)
- Severity: critical  |  Status: open
- First detected: 2026-12-13T18:26:42Z  |  Last anomaly: 2026-12-13T18:27:28Z
- Human review: **pending** 

> Hypotheses only; not confirmed diagnoses. Requires human review.

## Summary
5 sensor channel(s) deviated from baseline on ROBOT-007: current_a, encoder_deviation, rpm, temperature_c, vibration_mm_s.

## Event timeline
| Time (UTC) | Seq | Origin | Rule | Sensor | Severity | Reason |
|---|---|---|---|---|---|---|
| 2026-12-13T18:26:42Z | 50 | qnx_local | qnx:baseline_deviation | vibration_mm_s | warning | QNX local monitor: baseline_deviation on vibration_mm_s value=5.2878 limit=4.4943 baseline mean=4.494 std=0.100 z=7.9 |
| 2026-12-13T18:26:42Z | 50 | backend | baseline_deviation | vibration_mm_s | warning | vibration_mm_s=5.288 deviates 7.9 sigma from baseline mean 4.494 |
| 2026-12-13T18:26:45Z | 56 | qnx_local | qnx:baseline_deviation | current_a | warning | QNX local monitor: baseline_deviation on current_a value=8.5125 limit=8.0 baseline mean=8.000 std=0.080 z=6.4 |
| 2026-12-13T18:26:45Z | 56 | backend | baseline_deviation | current_a | warning | current_a=8.513 deviates 6.4 sigma from baseline mean 8.000 |
| 2026-12-13T18:26:54Z | 73 | qnx_local | qnx:threshold_warn | vibration_mm_s | warning | QNX local monitor: threshold_warn on vibration_mm_s value=7.4273 limit=7.0 warn threshold exceeded for 3 samples |
| 2026-12-13T18:26:54Z | 73 | qnx_local | qnx:baseline_deviation | temperature_c | warning | QNX local monitor: baseline_deviation on temperature_c value=61.9388 limit=60.0294 baseline mean=60.029 std=0.200 z=9.5 |
| 2026-12-13T18:26:54Z | 73 | backend | threshold | vibration_mm_s | warning | vibration_mm_s=7.427 >= warn threshold 7.0 for 3 samples |
| 2026-12-13T18:26:54Z | 73 | backend | baseline_deviation | temperature_c | warning | temperature_c=61.940 deviates 9.6 sigma from baseline mean 60.030 |
| 2026-12-13T18:27:00Z | 85 | qnx_local | qnx:baseline_deviation | rpm | warning | QNX local monitor: baseline_deviation on rpm value=1441.4224 limit=1459.954 baseline mean=1459.954 std=3.000 z=6.2 |
| 2026-12-13T18:27:00Z | 85 | backend | baseline_deviation | rpm | warning | rpm=1441.400 deviates 6.2 sigma from baseline mean 1459.957 |
| 2026-12-13T18:27:03Z | 91 | qnx_local | qnx:threshold_warn | current_a | warning | QNX local monitor: threshold_warn on current_a value=11.1451 limit=11.0 warn threshold exceeded for 3 samples |
| 2026-12-13T18:27:03Z | 91 | backend | threshold | current_a | warning | current_a=11.145 >= warn threshold 11.0 for 3 samples |
| 2026-12-13T18:27:07Z | 100 | qnx_local | qnx:baseline_deviation | encoder_deviation | warning | QNX local monitor: baseline_deviation on encoder_deviation value=0.0724 limit=0.0393 baseline mean=0.039 std=0.004 z=8.3 |
| 2026-12-13T18:27:07Z | 100 | backend | baseline_deviation | encoder_deviation | warning | encoder_deviation=0.072 deviates 8.3 sigma from baseline mean 0.039 |
| 2026-12-13T18:27:12Z | 110 | qnx_local | qnx:rate_of_change | temperature_c | warning | QNX local monitor: rate_of_change on temperature_c value=3.0948 limit=3.0 change 3.095 over 10 samples |
| 2026-12-13T18:27:12Z | 110 | backend | rate_of_change | temperature_c | warning | temperature_c changed 3.090 over 10 samples (limit 3.0) |
| 2026-12-13T18:27:15Z | 115 | qnx_local | qnx:threshold_critical | vibration_mm_s | critical | QNX local monitor: threshold_critical on vibration_mm_s value=11.1269 limit=11.0 critical threshold crossed |
| 2026-12-13T18:27:15Z | 115 | qnx_local | qnx:protective_action_simulated | vibration_mm_s | critical | QNX local monitor: protective_action_simulated on vibration_mm_s value=11.1269 limit=11.0 SIMULATION ONLY: demo response recorded; no hardware actuated |
| 2026-12-13T18:27:15Z | 115 | backend | threshold | vibration_mm_s | critical | vibration_mm_s=11.127 >= critical threshold 11.0 |
| 2026-12-13T18:27:19Z | 123 | qnx_local | qnx:threshold_warn | temperature_c | warning | QNX local monitor: threshold_warn on temperature_c value=75.9023 limit=75.0 warn threshold exceeded for 3 samples |
| 2026-12-13T18:27:19Z | 123 | backend | threshold | temperature_c | warning | temperature_c=75.900 >= warn threshold 75.0 for 3 samples |
| 2026-12-13T18:27:19Z | 124 | qnx_local | qnx:threshold_warn | encoder_deviation | warning | QNX local monitor: threshold_warn on encoder_deviation value=0.1274 limit=0.12 warn threshold exceeded for 3 samples |
| 2026-12-13T18:27:19Z | 124 | backend | threshold | encoder_deviation | warning | encoder_deviation=0.127 >= warn threshold 0.12 for 3 samples |
| 2026-12-13T18:27:24Z | 134 | qnx_local | qnx:threshold_critical | current_a | critical | QNX local monitor: threshold_critical on current_a value=15.0652 limit=15.0 critical threshold crossed |
| 2026-12-13T18:27:24Z | 134 | backend | threshold | current_a | critical | current_a=15.065 >= critical threshold 15.0 |
| 2026-12-13T18:27:26Z | 137 | qnx_local | qnx:rate_of_change | encoder_deviation | warning | QNX local monitor: rate_of_change on encoder_deviation value=0.0348 limit=0.03 change 0.035 over 10 samples |
| 2026-12-13T18:27:26Z | 137 | backend | rate_of_change | encoder_deviation | warning | encoder_deviation changed 0.035 over 10 samples (limit 0.03) |
| 2026-12-13T18:27:28Z | 141 | qnx_local | qnx:rate_of_change | encoder_deviation | warning | QNX local monitor: rate_of_change on encoder_deviation value=0.0336 limit=0.03 change 0.034 over 10 samples |
| 2026-12-13T18:27:28Z | 141 | backend | rate_of_change | encoder_deviation | warning | encoder_deviation changed 0.034 over 10 samples (limit 0.03) |

## Detection rules and thresholds
```json
{
 "thresholds": {
  "vibration_mm_s": [
   7.0,
   11.0
  ],
  "temperature_c": [
   75.0,
   90.0
  ],
  "current_a": [
   11.0,
   15.0
  ],
  "encoder_deviation": [
   0.12,
   0.25
  ]
 },
 "baseline_sigma": 6.0,
 "rate_limit": {
  "vibration_mm_s": 1.2,
  "temperature_c": 3.0,
  "current_a": 1.2,
  "encoder_deviation": 0.03,
  "rpm": 40.0
 },
 "persistence": 3
}
```

## Correlated evidence
- First abnormal measurement: [A1] vibration_mm_s via qnx:baseline_deviation (qnx_local) at 2026-12-13T18:26:42Z (seq 50): QNX local monitor: baseline_deviation on vibration_mm_s value=5.2878 limit=4.4943 baseline mean=4.494 std=0.100 z=7.9
- [A2] vibration_mm_s baseline_deviation (backend, warning) at 2026-12-13T18:26:42Z: vibration_mm_s=5.288 deviates 7.9 sigma from baseline mean 4.494
- [A3] current_a qnx:baseline_deviation (qnx_local, warning) at 2026-12-13T18:26:45Z: QNX local monitor: baseline_deviation on current_a value=8.5125 limit=8.0 baseline mean=8.000 std=0.080 z=6.4
- [A4] current_a baseline_deviation (backend, warning) at 2026-12-13T18:26:45Z: current_a=8.513 deviates 6.4 sigma from baseline mean 8.000
- [A5] vibration_mm_s qnx:threshold_warn (qnx_local, warning) at 2026-12-13T18:26:54Z: QNX local monitor: threshold_warn on vibration_mm_s value=7.4273 limit=7.0 warn threshold exceeded for 3 samples
- [A6] temperature_c qnx:baseline_deviation (qnx_local, warning) at 2026-12-13T18:26:54Z: QNX local monitor: baseline_deviation on temperature_c value=61.9388 limit=60.0294 baseline mean=60.029 std=0.200 z=9.5
- [A7] vibration_mm_s threshold (backend, warning) at 2026-12-13T18:26:54Z: vibration_mm_s=7.427 >= warn threshold 7.0 for 3 samples
- [A8] temperature_c baseline_deviation (backend, warning) at 2026-12-13T18:26:54Z: temperature_c=61.940 deviates 9.6 sigma from baseline mean 60.030
- [A9] rpm qnx:baseline_deviation (qnx_local, warning) at 2026-12-13T18:27:00Z: QNX local monitor: baseline_deviation on rpm value=1441.4224 limit=1459.954 baseline mean=1459.954 std=3.000 z=6.2
- [A10] rpm baseline_deviation (backend, warning) at 2026-12-13T18:27:00Z: rpm=1441.400 deviates 6.2 sigma from baseline mean 1459.957
- [A11] current_a qnx:threshold_warn (qnx_local, warning) at 2026-12-13T18:27:03Z: QNX local monitor: threshold_warn on current_a value=11.1451 limit=11.0 warn threshold exceeded for 3 samples
- [A12] current_a threshold (backend, warning) at 2026-12-13T18:27:03Z: current_a=11.145 >= warn threshold 11.0 for 3 samples
- [A13] encoder_deviation qnx:baseline_deviation (qnx_local, warning) at 2026-12-13T18:27:07Z: QNX local monitor: baseline_deviation on encoder_deviation value=0.0724 limit=0.0393 baseline mean=0.039 std=0.004 z=8.3
- [A14] encoder_deviation baseline_deviation (backend, warning) at 2026-12-13T18:27:07Z: encoder_deviation=0.072 deviates 8.3 sigma from baseline mean 0.039
- [A15] temperature_c qnx:rate_of_change (qnx_local, warning) at 2026-12-13T18:27:12Z: QNX local monitor: rate_of_change on temperature_c value=3.0948 limit=3.0 change 3.095 over 10 samples
- [A17] vibration_mm_s qnx:threshold_critical (qnx_local, critical) at 2026-12-13T18:27:15Z: QNX local monitor: threshold_critical on vibration_mm_s value=11.1269 limit=11.0 critical threshold crossed
- [A18] vibration_mm_s qnx:protective_action_simulated (qnx_local, critical) at 2026-12-13T18:27:15Z: QNX local monitor: protective_action_simulated on vibration_mm_s value=11.1269 limit=11.0 SIMULATION ONLY: demo response recorded; no hardware actuated
- [A19] vibration_mm_s threshold (backend, critical) at 2026-12-13T18:27:15Z: vibration_mm_s=11.127 >= critical threshold 11.0
- [A20] temperature_c qnx:threshold_warn (qnx_local, warning) at 2026-12-13T18:27:19Z: QNX local monitor: threshold_warn on temperature_c value=75.9023 limit=75.0 warn threshold exceeded for 3 samples
- [A21] temperature_c threshold (backend, warning) at 2026-12-13T18:27:19Z: temperature_c=75.900 >= warn threshold 75.0 for 3 samples
- [A22] encoder_deviation qnx:threshold_warn (qnx_local, warning) at 2026-12-13T18:27:19Z: QNX local monitor: threshold_warn on encoder_deviation value=0.1274 limit=0.12 warn threshold exceeded for 3 samples
- [A23] encoder_deviation threshold (backend, warning) at 2026-12-13T18:27:19Z: encoder_deviation=0.127 >= warn threshold 0.12 for 3 samples
- [A24] current_a qnx:threshold_critical (qnx_local, critical) at 2026-12-13T18:27:24Z: QNX local monitor: threshold_critical on current_a value=15.0652 limit=15.0 critical threshold crossed
- [A25] current_a threshold (backend, critical) at 2026-12-13T18:27:24Z: current_a=15.065 >= critical threshold 15.0
- [A26] encoder_deviation qnx:rate_of_change (qnx_local, warning) at 2026-12-13T18:27:26Z: QNX local monitor: rate_of_change on encoder_deviation value=0.0348 limit=0.03 change 0.035 over 10 samples
- [A28] encoder_deviation qnx:rate_of_change (qnx_local, warning) at 2026-12-13T18:27:28Z: QNX local monitor: rate_of_change on encoder_deviation value=0.0336 limit=0.03 change 0.034 over 10 samples
- Correlated sensors in window: current_a, encoder_deviation, rpm, temperature_c, vibration_mm_s; telemetry rows in investigation window: 149

## Hypotheses (ranked by evidence coverage)
### Possible bearing wear / increased mechanical friction  (confidence: moderate, coverage 1.0)
**Evidence for**
- vibration_mm_s deviated up from baseline [A1,A2,A5,A7,A17,A18,A19]
- temperature_c deviated up from baseline [A6,A8,A15,A16,A20,A21]
- current_a deviated up from baseline [A3,A4,A11,A12,A24,A25]
- rpm deviated down from baseline [A9,A10]
**Evidence against / not observed**
- none recorded
**Limitations**
- Rule-based heuristic on synthetic data; confidence reflects evidence coverage, not a validated probability.

### Possible mechanical misalignment  (confidence: moderate, coverage 1.0)
**Evidence for**
- vibration_mm_s deviated up from baseline [A1,A2,A5,A7,A17,A18,A19]
- encoder_deviation deviated up from baseline [A13,A14,A22,A23,A26,A27,A28,A29]
- temperature_c deviated up from baseline [A6,A8,A15,A16,A20,A21]
**Evidence against / not observed**
- none recorded
**Limitations**
- Rule-based heuristic on synthetic data; confidence reflects evidence coverage, not a validated probability.

### Possible abnormal motor loading  (confidence: moderate, coverage 0.86)
**Evidence for**
- current_a deviated up from baseline [A3,A4,A11,A12,A24,A25]
- rpm deviated down from baseline [A9,A10]
- temperature_c deviated up from baseline [A6,A8,A15,A16,A20,A21]
**Evidence against / not observed**
- vibration_mm_s deviated (up) [A1,A2,A5,A7,A17,A18,A19], which this hypothesis does not predict
**Limitations**
- Rule-based heuristic on synthetic data; confidence reflects evidence coverage, not a validated probability.

### Possible cooling-system degradation  (confidence: low-to-moderate, coverage 0.67)
**Evidence for**
- temperature_c deviated up from baseline [A6,A8,A15,A16,A20,A21]
**Evidence against / not observed**
- current_a deviated (up) [A3,A4,A11,A12,A24,A25], which this hypothesis does not predict
- vibration_mm_s deviated (up) [A1,A2,A5,A7,A17,A18,A19], which this hypothesis does not predict
**Limitations**
- Rule-based heuristic on synthetic data; confidence reflects evidence coverage, not a validated probability.

## Relevant telemetry (latest 40 samples)
| Seq | Time | vib mm/s | temp C | current A | rpm | enc dev | valid |
|---|---|---|---|---|---|---|---|
| 109 | 2026-12-13T18:27:12Z | 10.46 | 71.0 | 12.79 | 1418 | 0.088 | True |
| 110 | 2026-12-13T18:27:12Z | 10.57 | 71.3 | 12.71 | 1422 | 0.091 | True |
| 111 | 2026-12-13T18:27:13Z | 10.71 | 71.7 | 12.82 | 1418 | 0.095 | True |
| 112 | 2026-12-13T18:27:13Z | 10.66 | 72.1 | 12.92 | 1421 | 0.096 | True |
| 113 | 2026-12-13T18:27:14Z | 10.68 | 72.1 | 13.13 | 1415 | 0.095 | True |
| 114 | 2026-12-13T18:27:14Z | 10.94 | 72.4 | 13.22 | 1418 | 0.095 | True |
| 115 | 2026-12-13T18:27:15Z | 11.13 | 73.0 | 13.33 | 1416 | 0.103 | True |
| 116 | 2026-12-13T18:27:15Z | 11.11 | 73.4 | 13.35 | 1412 | 0.101 | True |
| 117 | 2026-12-13T18:27:16Z | 11.07 | 73.7 | 13.49 | 1411 | 0.105 | True |
| 118 | 2026-12-13T18:27:16Z | 11.21 | 74.1 | 13.54 | 1413 | 0.112 | True |
| 119 | 2026-12-13T18:27:17Z | 11.28 | 74.4 | 13.62 | 1413 | 0.111 | True |
| 120 | 2026-12-13T18:27:17Z | 11.45 | 74.5 | 13.78 | 1412 | 0.116 | True |
| 121 | 2026-12-13T18:27:18Z | 11.56 | 75.3 | 13.70 | 1411 | 0.119 | True |
| 122 | 2026-12-13T18:27:18Z | 11.51 | 75.5 | 13.89 | 1407 | 0.122 | True |
| 123 | 2026-12-13T18:27:19Z | 11.53 | 75.9 | 13.87 | 1407 | 0.124 | True |
| 124 | 2026-12-13T18:27:19Z | 11.70 | 75.8 | 14.06 | 1404 | 0.127 | True |
| 125 | 2026-12-13T18:27:20Z | 11.88 | 76.6 | 14.15 | 1404 | 0.128 | True |
| 126 | 2026-12-13T18:27:20Z | 11.92 | 76.7 | 14.24 | 1405 | 0.132 | True |
| 127 | 2026-12-13T18:27:21Z | 12.12 | 77.0 | 14.32 | 1407 | 0.134 | True |
| 128 | 2026-12-13T18:27:21Z | 12.16 | 77.6 | 14.36 | 1400 | 0.142 | True |
| 129 | 2026-12-13T18:27:22Z | 12.15 | 77.8 | 14.49 | 1405 | 0.144 | True |
| 130 | 2026-12-13T18:27:22Z | 12.30 | 78.6 | 14.52 | 1404 | 0.140 | True |
| 131 | 2026-12-13T18:27:23Z | 12.48 | 78.7 | 14.76 | 1402 | 0.150 | True |
| 132 | 2026-12-13T18:27:23Z | 12.41 | 79.1 | 14.76 | 1402 | 0.156 | True |
| 133 | 2026-12-13T18:27:24Z | 12.56 | 79.7 | 14.82 | 1398 | 0.152 | True |
| 134 | 2026-12-13T18:27:24Z | 12.74 | 80.1 | 15.06 | 1397 | 0.154 | True |
| 135 | 2026-12-13T18:27:25Z | 12.85 | 80.4 | 15.09 | 1400 | 0.164 | True |
| 136 | 2026-12-13T18:27:25Z | 12.88 | 80.9 | 15.26 | 1392 | 0.166 | True |
| 137 | 2026-12-13T18:27:26Z | 12.93 | 81.2 | 15.28 | 1395 | 0.169 | True |
| 138 | 2026-12-13T18:27:26Z | 12.82 | 81.7 | 15.40 | 1394 | 0.167 | True |
| 139 | 2026-12-13T18:27:27Z | 12.97 | 82.1 | 15.42 | 1395 | 0.177 | True |
| 140 | 2026-12-13T18:27:27Z | 13.01 | 82.5 | 15.55 | 1388 | 0.175 | True |
| 141 | 2026-12-13T18:27:28Z | 13.16 | 83.0 | 15.66 | 1391 | 0.184 | True |
| 142 | 2026-12-13T18:27:28Z | 13.16 | 83.6 | 15.71 | 1392 | 0.186 | True |
| 143 | 2026-12-13T18:27:29Z | 13.34 | 84.0 | 15.81 | 1388 | 0.191 | True |
| 144 | 2026-12-13T18:27:29Z | 13.37 | 84.5 | 16.00 | 1388 | 0.194 | True |
| 145 | 2026-12-13T18:27:30Z | 13.45 | 85.0 | 16.06 | 1383 | 0.197 | True |
| 146 | 2026-12-13T18:27:30Z | 13.76 | 85.2 | 16.15 | 1386 | 0.200 | True |
| 147 | 2026-12-13T18:27:31Z | 13.66 | 85.6 | 16.14 | 1387 | 0.205 | True |
| 148 | 2026-12-13T18:27:31Z | 13.69 | 85.9 | 16.28 | 1381 | 0.215 | True |

## Device-side (QNX) events
- 2026-12-13T18:26:42Z seq 50 baseline_deviation vibration_mm_s: baseline mean=4.494 std=0.100 z=7.9
- 2026-12-13T18:26:45Z seq 56 baseline_deviation current_a: baseline mean=8.000 std=0.080 z=6.4
- 2026-12-13T18:26:54Z seq 73 threshold_warn vibration_mm_s: warn threshold exceeded for 3 samples
- 2026-12-13T18:26:54Z seq 73 baseline_deviation temperature_c: baseline mean=60.029 std=0.200 z=9.5
- 2026-12-13T18:27:00Z seq 85 baseline_deviation rpm: baseline mean=1459.954 std=3.000 z=6.2
- 2026-12-13T18:27:03Z seq 91 threshold_warn current_a: warn threshold exceeded for 3 samples
- 2026-12-13T18:27:07Z seq 100 baseline_deviation encoder_deviation: baseline mean=0.039 std=0.004 z=8.3
- 2026-12-13T18:27:12Z seq 110 rate_of_change temperature_c: change 3.095 over 10 samples
- 2026-12-13T18:27:15Z seq 115 threshold_critical vibration_mm_s: critical threshold crossed
- 2026-12-13T18:27:15Z seq 115 protective_action_simulated vibration_mm_s: SIMULATION ONLY: demo response recorded; no hardware actuated
- 2026-12-13T18:27:19Z seq 123 threshold_warn temperature_c: warn threshold exceeded for 3 samples
- 2026-12-13T18:27:19Z seq 124 threshold_warn encoder_deviation: warn threshold exceeded for 3 samples
- 2026-12-13T18:27:24Z seq 134 threshold_critical current_a: critical threshold crossed
- 2026-12-13T18:27:26Z seq 137 rate_of_change encoder_deviation: change 0.035 over 10 samples
- 2026-12-13T18:27:28Z seq 141 rate_of_change encoder_deviation: change 0.034 over 10 samples

## Risk indicators (indicative)
```json
{
 "method": "least-squares slope over last <=40 valid samples; linear extrapolation",
 "indicators": [
  {
   "sensor": "vibration_mm_s",
   "latest": 13.693,
   "warn": 7.0,
   "critical": 11.0,
   "baseline": 10.461,
   "fraction_of_baseline_to_critical": 5.996,
   "trend": "no reliable rising trend"
  },
  {
   "sensor": "temperature_c",
   "latest": 85.94,
   "warn": 75.0,
   "critical": 90.0,
   "baseline": 71.05,
   "fraction_of_baseline_to_critical": 0.786,
   "slope_per_sample": 0.38745,
   "fit_r2": 0.996,
   "samples_to_critical": 10.5,
   "seconds_to_critical": 5.2,
   "confidence": "moderate"
  },
  {
   "sensor": "current_a",
   "latest": 16.281,
   "warn": 11.0,
   "critical": 15.0,
   "baseline": 12.795,
   "fraction_of_baseline_to_critical": 1.581,
   "trend": "no reliable rising trend"
  },
  {
   "sensor": "encoder_deviation",
   "latest": 0.2147,
   "warn": 0.12,
   "critical": 0.25,
   "baseline": 0.0883,
   "fraction_of_baseline_to_critical": 0.782,
   "slope_per_sample": 0.00313,
   "fit_r2": 0.99,
   "samples_to_critical": 11.3,
   "seconds_to_critical": 5.6,
   "confidence": "moderate"
  }
 ],
 "uncertainty": "Indicative only. Synthetic data; not a validated failure-prediction model."
}
```

## Missing information / limitations
- No maintenance history, load profile, or ambient temperature available.
- Data is SYNTHETIC; thresholds are demo values, not validated engineering limits.
- Baseline is the first 30 samples of the run and may not represent normal operating range.

## Recommended human checks
- Inspect bearings, coupling and shaft alignment of the affected axis.
- Check lubrication and cooling airflow; compare against maintenance records.
- Verify sensor calibration/wiring before acting on a single-channel deviation.
- Review with a qualified engineer before any operational decision.
