# Peer Review – Assignment 1 Order Book (Stéphane & Alexandra) – Tables

## Mixed workload, median seconds

| Mixed workload, median seconds | Stéphane A | Stéphane B | Alexandra A | Alexandra B |
| --- | --- | --- | --- | --- |
| 10k events | 1.04 | 0.037 | 0.64 | 0.030 |
| 100k events | 260.7 (1 run) | 0.37 | 144.3 (1 run) | 0.53 |
| Slowdown 10k → 100k | 251× | 10× | 225× | 18× |

## All workloads

| Workload | Stéphane A 10k (s) | Stéphane B 10k (s) | Alexandra A 10k (s) | Alexandra B 10k (s) | Stéphane B 100k (s) | Alexandra B 100k (s) |
| --- | --- | --- | --- | --- | --- | --- |
| buildup | 6.46 | 0.034 | 4.72 | 0.058 | 0.47 | 0.61 |
| crowded | 7.47 | 0.033 | 4.05 | 0.024 | 0.44 | 0.47 |
| mixed | 1.04 | 0.037 | 0.64 | 0.030 | 0.37 | 0.53 |
| sweep | 8.55 | 0.047 | 5.14 | 0.032 | 0.53 | 0.53 |
| cancel_churn | 0.019 | 0.020 | 0.016 | 0.016 | 0.25 | 0.22 |

## Correctness

| Check | Stéphane | Alexandra |
| --- | --- | --- |
| Worked example (b1, b2, b3, b4 for 1, 1, 3, 1 BTC; USD 359,400) | Pass | Pass |
| Own test suite | 69 of 69 pass | 220 of 224 pass (4 tooling tests fail on Linux) |
| A vs B, every event and final book, 5 workloads at 10k | Identical | Identical |
| Stéphane B vs Alexandra B, every event, 5 workloads at 100k | 0 differences, identical final books | 0 differences, identical final books |

## Results and dashboard requirement

| Requirement | Stéphane | Alexandra |
| --- | --- | --- |
| Machine-readable results table | Yes, nested JSON (no CSV) | Yes, JSON per run |
| Environment and settings metadata | Yes | Yes (Python, platform, machine per run) |
| Dashboard loads saved results, no rerun | Yes (Streamlit + offline HTML) | Yes (Streamlit) |
| Stopped or missing runs labelled | Yes, 132 stopped groups documented | Yes |
| Throughput and latency (P95/P99) | Yes | Yes |
| Memory including post-cancellation | Yes | Yes |
| Correctness outcomes table | Yes | Yes |
| At least one measured bottleneck explained | Partly: profiling section, no explicit bottleneck | Yes: buildup latency, A vs B |

## Summary

| | Stéphane | Alexandra |
| --- | --- | --- |
| Correctness | Correct; matches Alexandra on 500,000 events | Correct; matches Stéphane on 500,000 events |
| Version B design | Heaps + lazy cancellation, bounded cleanup | Sorted price lists with bisect, O(P) level changes |
| Speed at 100k (B) | Slightly faster on buildup (0.47 s vs 0.61 s) | Slightly faster on cancel churn (0.22 s vs 0.25 s) |
| Test-first evidence | Missing (acknowledged) | Present at every stage |
| Reproducibility | Python 3.14.5 + PowerShell; dense README | 4 tests fail off Windows |
| Main feedback | Add test-first evidence, simplify README, name a bottleneck | Fix Windows paths, state O(P) insort cost |
