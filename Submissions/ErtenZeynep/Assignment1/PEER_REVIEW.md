# Peer Review and Benchmark Reproduction

## Review identity

- Reviewer: Zeynep Erten (`ErtenZeynep`)
- Reviewed peer 1: Joga Singh (`SinghJoga`)
- Reviewed peer 2: Ben Lavi (`LaviBen`)
- Review date: 2026-12-03
- Scope: Version A and Version B at 10,000 and 100,000 events
- Status: Version A and Version B at 10,000 events completed; Version B at 100,000 events completed; Version A at 100,000 events partially observed and right-censored

## Purpose

This document records the independent reproduction and peer review of the
`SinghJoga` and `LaviBen` Assignment 1 implementations. Their results will be
compared with `ErtenZeynep` using matched workloads and the same measurement
environment. Peer source code must remain unchanged during this review.

## Comparison rule

The primary comparison is based on runtime for the same version, event count,
scenario, seed, and repetition. Each implementation must process its own
deterministically generated copy of the matched workload.

For every matched result:

```text
relative runtime = peer median runtime / ErtenZeynep median runtime
```

- A value greater than `1.00` means `ErtenZeynep` is that many times faster.
- A value equal to `1.00` means the measured runtimes are equal.
- A value below `1.00` means the peer is faster; peer speed relative to
  `ErtenZeynep` is `1 / relative runtime`.

No speed claim will be made for a failed, timed-out, unmatched, or incomplete
configuration.

## Reproduction protocol

- Use Version A (`baseline`) and Version B (`optimized` or `revised`, according
  to the reviewed project).
- Measure 10,000 and 100,000 events.
- Use the five assignment scenarios: `buildup`, `cancel_churn`, `crowded`,
  `mixed`, and `sweep`.
- Use the same seeds and repetition count for all three submissions.
- Use fresh order-book instances for every measured replay.
- Generate or load data before entering the timed region.
- Do not include dataset generation, file reading, JSON parsing, validation of
  saved output, or report writing in engine runtime.
- Record raw repetitions before calculating medians.
- Record failures and timeouts explicitly; never replace them with estimated
  runtimes.
- Run submissions sequentially on the same machine and record the execution
  order to make possible order or thermal effects visible.

## Environment

| Field | Recorded value |
|---|---|
| Date and time | 2026-12-03 15:30 UTC |
| Operating system | Windows 11 (`10.0.26200`, AMD64) |
| Python version | CPython 3.14.5 |
| Processor | AMD64 Family 26 Model 104 Stepping 0, AuthenticAMD |
| Logical CPU count | 12 |
| Total memory | Pending |
| Power mode | Pending |
| Background-load notes | Pending |
| Git commit or source fingerprint | Per-submission baseline SHA-256 recorded in every raw row |

## Dataset verification

The supplied 10,000-event gzip files were found and independently counted.
Each of the five files in all three submissions contains exactly 10,000 JSONL
events. The 100,000-event inputs were generated once outside measurement with
the preserved instructor generator and the exact same files were supplied to
all three implementations. Their event counts and SHA-256 values are recorded
in the Version B 100k workload manifest.

| Submission | 10k data | 100k data | Verification status |
|---|---|---|---|
| ErtenZeynep | Five supplied files | Five shared generated files | 10k and 100k verified |
| SinghJoga | Five supplied files | Same five shared generated files | 10k and 100k verified |
| LaviBen | Five supplied files | Same five shared generated files | 10k and 100k verified |

## Commands used

Exact commands will be copied here before each run.

### ErtenZeynep

```powershell
# Run from the repository root; the reviewer harness invokes all three
# submissions in rotating order.
python Submissions\ErtenZeynep\Assignment1\peer_review_benchmark.py

# Version B 10k
python Submissions\ErtenZeynep\Assignment1\peer_review_benchmark.py --version B

# Version B 100k
python Submissions\ErtenZeynep\Assignment1\peer_review_benchmark_100k.py
```

### SinghJoga

```powershell
# Invoked in isolated worker processes by peer_review_benchmark.py:
python Submissions\ErtenZeynep\Assignment1\peer_review_benchmark.py --worker --submission SinghJoga --scenario <scenario> --repetition <1-5>
```

### LaviBen

```powershell
# Invoked in isolated worker processes by peer_review_benchmark.py:
python Submissions\ErtenZeynep\Assignment1\peer_review_benchmark.py --worker --submission LaviBen --scenario <scenario> --repetition <1-5>
```

The same worker form with `--submission ErtenZeynep` measured the reviewer
baseline. The controller set `PYTHONHASHSEED=0`, used a fresh process for every
measurement, performed a 1,000-event disposable same-class warm-up, forced
garbage collection, and then measured a fresh book.

## Raw-run evidence

Raw results must be saved as machine-readable files. Add one row per measured
repetition or link the saved file containing those rows.

| Submission | Version | Events | Scenario | Seed | Repetition | Runtime (s) | Status | Evidence file |
|---|---:|---:|---|---:|---:|---:|---|---|
| All three | A | 10,000 | All five | 42 | 1-5 | See raw file | 75/75 completed | `peer_review_results/version_a_10k_20261203T152312Z/raw_results.jsonl` |
| All three | B | 10,000 | All five | 42 | 1-5 | See raw file | 75/75 completed | `peer_review_results/version_b_10k_20261203T155950Z/raw_results.jsonl` |
| All three | B | 100,000 | All five | 42 | 1-5 | See raw file | 75/75 completed | `peer_review_results/version_b_100k_20261203T160433Z/raw_results.jsonl` |

Supporting evidence:

- `peer_review_results/version_a_10k_20261203T152312Z/scenario_summary.csv`
- `peer_review_results/version_a_10k_20261203T152312Z/summary.json`
- `peer_review_results/version_a_10k_20261203T152312Z/environment.json`
- `peer_review_results/version_b_10k_20261203T155950Z/scenario_summary.csv`
- `peer_review_results/version_b_10k_20261203T155950Z/summary.json`
- `peer_review_results/version_b_10k_20261203T155950Z/environment.json`
- `peer_review_results/version_b_100k_20261203T160433Z/scenario_summary.csv`
- `peer_review_results/version_b_100k_20261203T160433Z/summary.json`
- `peer_review_results/version_b_100k_20261203T160433Z/environment.json`
- `peer_review_results/version_b_100k_20261203T160433Z/workload_manifest.json`

All 75 raw rows have status `completed`. For each scenario, all three
submissions used one identical workload SHA-256 and produced one identical
normalized final-state digest across all repetitions.

### Version A, 10k scenario medians

| Scenario | ErtenZeynep median (s) | SinghJoga median (s) | Singh / Erten | LaviBen median (s) | Lavi / Erten |
|---|---:|---:|---:|---:|---:|
| buildup | 8.429908 | 10.526061 | 1.249 | 4.816711 | 0.571 |
| cancel_churn | 0.020916 | 0.026375 | 1.261 | 0.020585 | 0.984 |
| crowded | 8.056882 | 9.327157 | 1.158 | 5.008983 | 0.622 |
| mixed | 0.894826 | 0.901640 | 1.008 | 0.659591 | 0.737 |
| sweep | 8.750171 | 9.753442 | 1.115 | 7.175786 | 0.820 |

### Version A, 100k partial observations

The 100k run was stopped before completion and must not be interpreted as a
five-repeat benchmark. Ten protocol-valid rows were saved in
`peer_review_results/version_a_100k_20261203T153503Z/raw_results.jsonl`.
`INCOMPLETE_RUN.json` in the same directory records why the run ended.

| Submission | Scenario | Repetition | Observation |
|---|---|---:|---|
| ErtenZeynep | buildup | 1 | Timeout at the 120 s engine limit; right-censored |
| SinghJoga | buildup | 1 | Timeout at the 120 s engine limit; right-censored |
| LaviBen | buildup | 1 | Timeout at the 120 s engine limit; right-censored |
| ErtenZeynep | cancel_churn | 1 | Completed in 0.228174 s |
| SinghJoga | cancel_churn | 1 | Completed in 0.282661 s |
| LaviBen | cancel_churn | 1 | Completed in 0.298895 s |
| ErtenZeynep | crowded | 1 | Timeout at the 120 s engine limit; right-censored |
| SinghJoga | crowded | 1 | Timeout at the 120 s engine limit; right-censored |
| LaviBen | crowded | 1 | Timeout at the 120 s engine limit; right-censored |
| ErtenZeynep | mixed | 1 | Timeout at the 120 s engine limit; right-censored |

The attempted SinghJoga `mixed` worker exposed a Windows watchdog problem in
the reviewer harness and did not produce a protocol-valid row. It is excluded,
not relabelled as a benchmark timeout. The watchdog was subsequently replaced
with a parent/worker handshake, but the corrected 100k run was not started
because the review moved to Version B. No `sweep` 100k observation was made.
No 100k medians, suite totals, or peer speed ratios are reported.

### Version B, 10k scenario medians

The Version B matched run completed 75/75 measurements. For each scenario,
the three submissions used one identical workload SHA-256 and produced one
identical normalized final-state digest across all repetitions.

| Scenario | ErtenZeynep median (s) | SinghJoga median (s) | Singh / Erten | LaviBen median (s) | Lavi / Erten |
|---|---:|---:|---:|---:|---:|
| buildup | 0.091896 | 0.083002 | 0.903 | 0.078082 | 0.850 |
| cancel_churn | 0.039233 | 0.046153 | 1.176 | 0.028121 | 0.717 |
| crowded | 0.049243 | 0.053484 | 1.086 | 0.039216 | 0.796 |
| mixed | 0.067775 | 0.050345 | 0.743 | 0.041680 | 0.615 |
| sweep | 0.076737 | 0.085972 | 1.120 | 0.069481 | 0.905 |

### Version B, 100k scenario medians

The Version B 100k matched run completed 75/75 measurements with no timeout.
For every scenario, all three submissions used the same workload SHA-256 and
produced the same normalized final-state digest across all repetitions.

| Scenario | ErtenZeynep median (s) | SinghJoga median (s) | Singh / Erten | LaviBen median (s) | Lavi / Erten |
|---|---:|---:|---:|---:|---:|
| buildup | 0.686637 | 0.631083 | 0.919 | 0.474250 | 0.691 |
| cancel_churn | 0.298829 | 0.290958 | 0.974 | 0.236117 | 0.790 |
| crowded | 0.477193 | 0.497977 | 1.044 | 0.462986 | 0.970 |
| mixed | 0.415989 | 0.428741 | 1.031 | 0.347603 | 0.836 |
| sweep | 0.657309 | 0.615604 | 0.937 | 0.497132 | 0.756 |

## Runtime summary

All summary values remain pending until the complete matched runs have been
saved and checked.

| Submission | Version | Events | Completed configurations | Median runtime (s) | Notes |
|---|---:|---:|---:|---:|---|
| ErtenZeynep | A | 10,000 | 5/5 scenarios, five repeats each | 26.152703 | Sum of five scenario medians |
| SinghJoga | A | 10,000 | 5/5 scenarios, five repeats each | 30.534674 | Sum of five scenario medians |
| LaviBen | A | 10,000 | 5/5 scenarios, five repeats each | 17.681657 | Sum of five scenario medians |
| ErtenZeynep | B | 10,000 | 5/5 scenarios, five repeats each | 0.324884 | Sum of five scenario medians |
| SinghJoga | B | 10,000 | 5/5 scenarios, five repeats each | 0.318955 | Sum of five scenario medians |
| LaviBen | B | 10,000 | 5/5 scenarios, five repeats each | 0.256580 | Sum of five scenario medians |
| ErtenZeynep | A | 100,000 | Incomplete: 4 first repetitions recorded | N/A | Three timeouts and one completed cancel_churn observation |
| SinghJoga | A | 100,000 | Incomplete: 3 first repetitions recorded | N/A | Two timeouts and one completed cancel_churn observation |
| LaviBen | A | 100,000 | Incomplete: 3 first repetitions recorded | N/A | Two timeouts and one completed cancel_churn observation |
| ErtenZeynep | B | 100,000 | 5/5 scenarios, five repeats each | 2.535957 | Sum of five scenario medians |
| SinghJoga | B | 100,000 | 5/5 scenarios, five repeats each | 2.464364 | Sum of five scenario medians |
| LaviBen | B | 100,000 | 5/5 scenarios, five repeats each | 2.018088 | Sum of five scenario medians |

## Comparison with ErtenZeynep

Ratios must be calculated only from matched configuration medians.

| Peer | Version | Events | Peer median (s) | ErtenZeynep median (s) | Peer / Erten ratio | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| SinghJoga | A | 10,000 | 30.534674 | 26.152703 | 1.168 | ErtenZeynep is 1.168x faster over the matched five-scenario suite |
| LaviBen | A | 10,000 | 17.681657 | 26.152703 | 0.676 | LaviBen is 1.479x faster over the matched five-scenario suite |
| SinghJoga | B | 10,000 | 0.318955 | 0.324884 | 0.982 | SinghJoga is 1.019x faster over the matched five-scenario suite |
| LaviBen | B | 10,000 | 0.256580 | 0.324884 | 0.790 | LaviBen is 1.266x faster over the matched five-scenario suite |
| SinghJoga | A | 100,000 | N/A | N/A | N/A | Incomplete/right-censored; no comparison claim |
| LaviBen | A | 100,000 | N/A | N/A | N/A | Incomplete/right-censored; no comparison claim |
| SinghJoga | B | 100,000 | 2.464364 | 2.535957 | 0.972 | SinghJoga is 1.029x faster over the matched five-scenario suite |
| LaviBen | B | 100,000 | 2.018088 | 2.535957 | 0.796 | LaviBen is 1.257x faster over the matched five-scenario suite |

## Version A to Version B improvement

For each submission, calculate the within-submission speedup as:

```text
Version B speedup = Version A median runtime / Version B median runtime
```

| Submission | Events | Version A median (s) | Version B median (s) | A / B speedup | Interpretation |
|---|---:|---:|---:|---:|---|
| ErtenZeynep | 10,000 | 26.152703 | 0.324884 | 80.498x | Version B is 80.498x faster on the sum of scenario medians |
| SinghJoga | 10,000 | 30.534674 | 0.318955 | 95.734x | Version B is 95.734x faster on the sum of scenario medians |
| LaviBen | 10,000 | 17.681657 | 0.256580 | 68.913x | Version B is 68.913x faster on the sum of scenario medians |
| ErtenZeynep | 100,000 | N/A | 2.535957 | N/A | Version A incomplete/right-censored; no A/B speedup claim |
| SinghJoga | 100,000 | N/A | 2.464364 | N/A | Version A incomplete/right-censored; no A/B speedup claim |
| LaviBen | 100,000 | N/A | 2.018088 | N/A | Version A incomplete/right-censored; no A/B speedup claim |

## Code review: SinghJoga

### Version A

- Implementation reviewed: `orderbook/baseline.py`
- Findings: Pending

### Version B

- Implementation reviewed: `orderbook/revised.py`
- Findings: Pending

### Reproduction assessment

Pending.

## Code review: LaviBen

### Version A

- Implementation reviewed: `orderbook/baseline.py`
- Findings: Pending

### Version B

- Implementation reviewed: `orderbook/revised.py`
- Findings: Pending

### Reproduction assessment

Pending.

## Limitations and anomalies

- The completed comparison covers Version A and Version B at 10,000 events and
  Version B at 100,000 events, seed 42, and one machine/session only. Version A
  100k has only ten partial observations and supports no aggregate comparison.
- The suite value is the sum of five independently calculated scenario
  medians, not the median of one combined workload.
- Runtime excludes input reading and JSON parsing. It represents the fresh
  order-book event-processing loop only.
- Normalized final states matched, but the benchmark is not a substitute for a
  full event-by-event correctness test.
- Observable run-to-run spread was largest for some long `sweep`, `buildup`,
  and `crowded` measurements; medians of five are reported rather than single
  observations.

## Final peer-review conclusion

For Version A at 10,000 events, all 75 matched measurements completed and all
normalized final states agreed. On the sum of the five scenario medians,
`ErtenZeynep` took 26.152703 seconds, `SinghJoga` took 30.534674 seconds, and
`LaviBen` took 17.681657 seconds. This makes `ErtenZeynep` 1.168x faster than
`SinghJoga`, while `LaviBen` is 1.479x faster than `ErtenZeynep` for this
specific Version A 10k protocol. The partial Version A 100k run established
120-second right-censoring for all three `buildup` and `crowded` first
repetitions and for the ErtenZeynep `mixed` first repetition; only the three
single `cancel_churn` observations completed. Those partial observations do
not support medians or speed claims. For Version B 10k, the corresponding
five-scenario totals were 0.324884 seconds for `ErtenZeynep`, 0.318955 seconds
for `SinghJoga`, and 0.256580 seconds for `LaviBen`; SinghJoga was 1.019x and
LaviBen was 1.266x faster than ErtenZeynep under this protocol. Relative to
each submission's Version A result, Version B improved the five-scenario total
by 80.498x, 95.734x, and 68.913x respectively. Version B 100k also completed
75/75 measurements: the five-scenario totals were 2.535957 seconds for
`ErtenZeynep`, 2.464364 seconds for `SinghJoga`, and 2.018088 seconds for
`LaviBen`. SinghJoga was 1.029x and LaviBen was 1.257x faster than ErtenZeynep
under the matched Version B 100k protocol. No Version A/B 100k speedup is
claimed because the Version A 100k evidence is incomplete and right-censored.
