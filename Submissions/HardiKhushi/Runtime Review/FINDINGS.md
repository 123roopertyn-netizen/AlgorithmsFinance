# Assignment 1 runtime review

Fresh measurements of isolated, unchanged engine copies.

10k/100k mean input events per complete replay, not that many whole-dataset repetitions.

## Conclusions

At 10,000 events, Version B's fastest complete result is **WelscherYannick**, averaging **7.719 ms** across the five workloads. Second place, LiuHaina, takes 1.95 times as long.

At 10,000 events, Version A's fastest complete result is **WelscherYannick**, averaging **942.463 ms** across the five workloads. Second place, HardiKhushi, takes 3.11 times as long.

At 100,000 events, Version B's fastest complete result is **WelscherYannick**, averaging **89.867 ms** across the five workloads. Second place, LiuHaina, takes 1.87 times as long.

At 100,000 events, Version A has no complete five-workload comparison, so an overall ranking would be unsupported. Per-workload completed times and stopped attempts remain available below.

Version B is not automatically fastest on every workload. The following cases have a lower measured Version A median; compare the sample ranges in the dashboard before interpreting small differences:

- HardiKhushi, 10,000 events, cancel_churn: A 12.046 ms; B 13.370 ms.
- HardiKhushi, 100,000 events, cancel_churn: A 122.179 ms; B 135.108 ms.
- LiuHaina, 10,000 events, cancel_churn: A 10.589 ms; B 11.621 ms.
- LiuHaina, 100,000 events, cancel_churn: A 107.086 ms; B 118.641 ms.

## Version B (revised) rankings

Each time is the equally weighted average of five workload medians. Each workload median pools five measured repeats for each of three seeds (15 samples). Lower is faster.

| Events per replay | Rank | Student | Average time (ms) | Total for five replays (s) |
|---|---|---|---|---|
| 10,000 | 1 | WelscherYannick | 7.719 | 0.038594 |
| 10,000 | 2 | LiuHaina | 15.028 | 0.075139 |
| 10,000 | 3 | HardiKhushi | 16.756 | 0.083781 |
| 100,000 | 1 | WelscherYannick | 89.867 | 0.449334 |
| 100,000 | 2 | LiuHaina | 168.413 | 0.842063 |
| 100,000 | 3 | HardiKhushi | 184.742 | 0.923710 |

## Version A (baseline) rankings

Only complete five-workload comparisons receive an overall rank. Missing size/student combinations are incomplete and remain unranked.

| Events per replay | Rank | Student | Average time (ms) | Total for five replays (s) |
|---|---|---|---|---|
| 10,000 | 1 | WelscherYannick | 942.463 | 4.712315 |
| 10,000 | 2 | HardiKhushi | 2928.383 | 14.641914 |
| 10,000 | 3 | LiuHaina | 3729.137 | 18.645687 |

## Per-workload results

Times below are complete-replay medians in milliseconds. Incomplete cases have no assigned runtime or rank.

| Student | Version | Events | Workload | Median (ms) | Samples | Timeout trials |
|---|---|---|---|---|---|---|
| HardiKhushi | A (baseline) | 10,000 | buildup | 4313.771 | 15/15 | 0 |
| HardiKhushi | A (baseline) | 10,000 | cancel_churn | 12.046 | 15/15 | 0 |
| HardiKhushi | A (baseline) | 10,000 | crowded | 4328.687 | 15/15 | 0 |
| HardiKhushi | A (baseline) | 10,000 | mixed | 646.090 | 15/15 | 0 |
| HardiKhushi | A (baseline) | 10,000 | sweep | 5341.320 | 15/15 | 0 |
| HardiKhushi | A (baseline) | 100,000 | buildup | Incomplete (trial limit) | 0/15 | 3 |
| HardiKhushi | A (baseline) | 100,000 | cancel_churn | 122.179 | 15/15 | 0 |
| HardiKhushi | A (baseline) | 100,000 | crowded | Incomplete (trial limit) | 0/15 | 3 |
| HardiKhushi | A (baseline) | 100,000 | mixed | Incomplete (trial limit) | 0/15 | 3 |
| HardiKhushi | A (baseline) | 100,000 | sweep | Incomplete (trial limit) | 0/15 | 3 |
| HardiKhushi | B (revised) | 10,000 | buildup | 17.041 | 15/15 | 0 |
| HardiKhushi | B (revised) | 10,000 | cancel_churn | 13.370 | 15/15 | 0 |
| HardiKhushi | B (revised) | 10,000 | crowded | 15.705 | 15/15 | 0 |
| HardiKhushi | B (revised) | 10,000 | mixed | 18.052 | 15/15 | 0 |
| HardiKhushi | B (revised) | 10,000 | sweep | 19.613 | 15/15 | 0 |
| HardiKhushi | B (revised) | 100,000 | buildup | 192.587 | 15/15 | 0 |
| HardiKhushi | B (revised) | 100,000 | cancel_churn | 135.108 | 15/15 | 0 |
| HardiKhushi | B (revised) | 100,000 | crowded | 183.900 | 15/15 | 0 |
| HardiKhushi | B (revised) | 100,000 | mixed | 179.310 | 15/15 | 0 |
| HardiKhushi | B (revised) | 100,000 | sweep | 232.805 | 15/15 | 0 |
| LiuHaina | A (baseline) | 10,000 | buildup | 5986.074 | 15/15 | 0 |
| LiuHaina | A (baseline) | 10,000 | cancel_churn | 10.589 | 15/15 | 0 |
| LiuHaina | A (baseline) | 10,000 | crowded | 5987.380 | 15/15 | 0 |
| LiuHaina | A (baseline) | 10,000 | mixed | 852.268 | 15/15 | 0 |
| LiuHaina | A (baseline) | 10,000 | sweep | 5809.376 | 15/15 | 0 |
| LiuHaina | A (baseline) | 100,000 | buildup | Incomplete (trial limit) | 0/15 | 3 |
| LiuHaina | A (baseline) | 100,000 | cancel_churn | 107.086 | 15/15 | 0 |
| LiuHaina | A (baseline) | 100,000 | crowded | Incomplete (trial limit) | 0/15 | 3 |
| LiuHaina | A (baseline) | 100,000 | mixed | Incomplete (trial limit) | 0/15 | 3 |
| LiuHaina | A (baseline) | 100,000 | sweep | Incomplete (trial limit) | 0/15 | 3 |
| LiuHaina | B (revised) | 10,000 | buildup | 14.930 | 15/15 | 0 |
| LiuHaina | B (revised) | 10,000 | cancel_churn | 11.621 | 15/15 | 0 |
| LiuHaina | B (revised) | 10,000 | crowded | 13.929 | 15/15 | 0 |
| LiuHaina | B (revised) | 10,000 | mixed | 16.550 | 15/15 | 0 |
| LiuHaina | B (revised) | 10,000 | sweep | 18.109 | 15/15 | 0 |
| LiuHaina | B (revised) | 100,000 | buildup | 177.120 | 15/15 | 0 |
| LiuHaina | B (revised) | 100,000 | cancel_churn | 118.641 | 15/15 | 0 |
| LiuHaina | B (revised) | 100,000 | crowded | 166.675 | 15/15 | 0 |
| LiuHaina | B (revised) | 100,000 | mixed | 166.594 | 15/15 | 0 |
| LiuHaina | B (revised) | 100,000 | sweep | 213.033 | 15/15 | 0 |
| WelscherYannick | A (baseline) | 10,000 | buildup | 1529.091 | 15/15 | 0 |
| WelscherYannick | A (baseline) | 10,000 | cancel_churn | 8.851 | 15/15 | 0 |
| WelscherYannick | A (baseline) | 10,000 | crowded | 1531.878 | 15/15 | 0 |
| WelscherYannick | A (baseline) | 10,000 | mixed | 220.826 | 15/15 | 0 |
| WelscherYannick | A (baseline) | 10,000 | sweep | 1421.669 | 15/15 | 0 |
| WelscherYannick | A (baseline) | 100,000 | buildup | Incomplete (trial limit) | 0/15 | 3 |
| WelscherYannick | A (baseline) | 100,000 | cancel_churn | 88.105 | 15/15 | 0 |
| WelscherYannick | A (baseline) | 100,000 | crowded | Incomplete (trial limit) | 0/15 | 3 |
| WelscherYannick | A (baseline) | 100,000 | mixed | Incomplete (trial limit) | 0/15 | 3 |
| WelscherYannick | A (baseline) | 100,000 | sweep | Incomplete (trial limit) | 0/15 | 3 |
| WelscherYannick | B (revised) | 10,000 | buildup | 7.517 | 15/15 | 0 |
| WelscherYannick | B (revised) | 10,000 | cancel_churn | 6.214 | 15/15 | 0 |
| WelscherYannick | B (revised) | 10,000 | crowded | 6.599 | 15/15 | 0 |
| WelscherYannick | B (revised) | 10,000 | mixed | 9.010 | 15/15 | 0 |
| WelscherYannick | B (revised) | 10,000 | sweep | 9.254 | 15/15 | 0 |
| WelscherYannick | B (revised) | 100,000 | buildup | 95.333 | 15/15 | 0 |
| WelscherYannick | B (revised) | 100,000 | cancel_churn | 63.218 | 15/15 | 0 |
| WelscherYannick | B (revised) | 100,000 | crowded | 86.732 | 15/15 | 0 |
| WelscherYannick | B (revised) | 100,000 | mixed | 90.695 | 15/15 | 0 |
| WelscherYannick | B (revised) | 100,000 | sweep | 113.355 | 15/15 | 0 |

## Interpretation and boundaries

Version A is each student's original baseline; Version B is their revised implementation. Version B forms the primary comparison. Version A has separate rankings and can be compared with B using the dashboard's implementation filter. Incomplete baselines cannot be given a complete five-workload rank.

One untimed full-stream warmup precedes five timed repeats on a fresh book. The processes run serially, with engine order shuffled within workloads. Inputs, Python interpreter, hash seed, workload sizes, and trial deadlines are shared. Garbage collection remains enabled; an explicit collection occurs before each trial, outside the timer.

Each trial has a 10-second limit. A timed-out warmup or repeat stops that configuration; the remaining repeats are unattempted. A timeout is a censored observation, never zero or an invented completion time. Timeouts on warmups are identified in the raw table.

Timing covers processing all preloaded event dictionaries through each engine's public dispatcher, including validation, matching, cancellations and result creation. It excludes process startup, imports, input generation, gzip/JSON parsing, empty-book creation, validation and final snapshots. It is not end-to-end file replay time or per-event latency.

Five synthetic scenarios exercise different behavior; the average weights them equally. Results apply to this machine, interpreter and input generator. A synthetic workload win does not establish a universal ranking. These are elapsed wall times, so OS scheduling and other machine activity can affect small differences.

The worked example has independently specified fills and final orders. An additional 90,000 small-stream event results agree across all six engines. Every completed benchmark trial has an agreeing final canonical book and last result; benchmark input dictionaries and original/copied source hashes are checked. This does not constitute a complete correctness proof.

See `results/environment.json`, `sources.json`, `inputs.json`, `correctness.json`, `verification.json`, `raw_trials.jsonl` and the CSV exports for reproducible evidence.

Measured interpreter: 3.14.7 (v3.14.7:823f0323ee6, Aug  5 2026, 07:07:01) [Clang 21.0.0 (clang-2100.1.1.101)]. OS: macOS-26.6.2-arm64-arm-64bit-Mach-O. Started: 2026-12-03T15:35:06.603717+00:00.
