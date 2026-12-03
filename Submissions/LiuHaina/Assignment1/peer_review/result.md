# Assignment 1, peer runtime comparison: LiuHaina (reference) vs. Yannick Welscher and Huize Peng

LiuHaina, 3 December 2026.

I reran the Assignment 1 limit-order-book implementations of my two peers, Yannick Welscher and Huize Peng, alongside my own on the same generated event streams. My code is the comparison baseline: **LiuHaina = factor 1**. This is a report-only submission; supporting files mentioned below are retained locally, not included as attachments. The implementations were copied unchanged; this report uses the new three-author run, not the earlier two-author timings.

## Summary

- **Version B.** Yannick uses **0.545x** my runtime at 10k events and **0.589x** at 100k. Huize uses **1.384x** and **1.383x**, respectively. These are geometric means of the five workload factors: Yannick takes less time than my B in these measurements, while Huize takes more.
- **Version A.** My A reached the five-second cap for some 10k buildup/crowded seed configurations. A five-scenario A comparison at 10k therefore cannot be computed; available cells and their scope are shown below.
- **B against A.** Revisions help substantially when the active book grows, but not uniformly on cancel churn, where the book contains at most one live order. The per-engine A/B factors below avoid attributing a large improvement to B alone when A is also different.
- **Correctness, now extended to full streams.** Using LiuHaina B as reference, **105/105 full-stream comparisons passed**: B at 10k/100k and A at 10k, all five workloads and seeds 42/43/44. Every result was directly compared; 3,750 cumulative-hash checkpoints and 105 final books were checked. Result mismatches: 0; checkpoint mismatches: 0. These checks are outside performance timing; details and any incomplete runs are recorded below.
- **Invalid input.** Huize A/B raise `TypeError` for array-valued `type` or `side`. Yannick and my A/B reject these probes normally. This is separate from the valid-stream runtime measurements.

## Code under test

All measured code matches the pinned repository snapshot [`be92fd501991ebf8aca829cf92981a21e28e5281`](https://github.com/cogeorg/AlgorithmsFinance/tree/be92fd501991ebf8aca829cf92981a21e28e5281/Submissions/). This is the tested repository commit, not a separately resolved last-edit commit for each student. My twelve copied source/test/fixture files also match that snapshot.

| Student | Version A | Version B | Validated dispatcher |
| --- | --- | --- | --- |
| LiuHaina (reference) | `LiuHaina/Assignment1/lob/version_a.py` | `lob/version_b.py` | `process_event` |
| Yannick Welscher | `WelscherYannick/Assignment1/lob/book_a.py` | `lob/book_b.py` | `process` |
| Huize Peng | `PengHuize/Assignment1/lob/baseline.py` | `lob/optimized.py` | `process_event` |

Paths start at `Submissions/`. Peer copies were downloaded and Git-blob verified; my local snapshot was additionally checked against upstream. Full SHA-256 fingerprints are recorded in source_manifest.json (`source_manifest.json`, retained locally) and own_source_manifest.json (`own_source_manifest.json`, retained locally). No student engine was modified.

## Method

- **Streams.** Five supplied scenarios: `buildup`, `crowded`, `mixed`, `sweep`, `cancel_churn`; 1k, 10k and 100k events; seeds 42, 43 and 44; generator `levels=1000`. Crowded overrides this to four possible prices per side. One unchanged supplied generator created the same events for all engines; canonical input hashes were checked equal for every shared configuration. Inputs were generated and hashed before timing.
- **Isolation and timing.** One fresh Python child process per author/version/workload/size/seed configuration. Workers ran sequentially in a reproducibly shuffled order. `time.perf_counter` covers the validated dispatcher loop, matching, return-value creation/disposal and a completion counter. Imports, parsing/generation, book construction, final inspection, book teardown and memory tracing are excluded. Results are discarded as events complete; full result history is not retained.
- **Warm-up and repeats.** One untimed warm-up on the first 1,000 events, then up to five full replays with fresh books. GC remains on, with `gc.collect()` outside timing. A table time is the **median of three seed-specific medians**, each based on five completed repeats. It is not a single seed-42 median.
- **Timeouts.** Five seconds per replay. After a timeout, further repeats for that configuration stop. There are 270 seed configurations: **230 complete, 40 capped**. The 1196 raw attempts include 1156 completed trials and 40 interrupted trials; some completed trials belong to a configuration that later timed out. `TO` means at least one seed did not finish five repeats. It is not a measured full duration, and no completion time is imputed.
- **Correctness, separate from timing.** The original 300-event checks retain the credited, unmodified Yannick specification oracle and all post-event book checks. The supplemental full-stream run regenerates the exact timing streams and verifies their canonical input hashes against `timing_raw.csv`. LiuHaina B writes canonical result records and a complete final book. Each peer B replay (10k/100k) and each of the three A replays (10k) compares EVERY result byte-for-byte, compares cumulative SHA-256 every 1,000 events, and compares the full final ordered book. Sorted JSON object keys do not alter fill/book list order; no fields or rejection reasons are dropped. Full-stream intermediate books are not snapshotted. This is differential agreement with my reference, not an independent proof of financial correctness.
- **Machine.** Apple M2, 8 logical CPUs, 8 GiB RAM, macOS 15.7.3 arm64, CPython 3.13.0; `python3 -B`, standard-library engines. AC/battery status, Low Power Mode and thermal state were not logged; no canary or `caffeinate` control was used. Small timing differences and outliers should be treated cautiously.
- **Not run.** No million-event benchmark, additional 220k cancel-heavy generator, or large-queue cancellation microbenchmark was run. Version A at 100k was attempted under the same cap; its stops are retained. The copied author tests were run (scope below), but complete author benchmark/dashboard pipelines were not invoked.

## Results

**Median seconds. Factor = peer time / my time for the same version, workload and size.** Below 1 means less time than mine; above 1 means more. My factor is 1 only when my full aggregate time is available. `N/A` means the peer or reference aggregate is unavailable. Factors use unrounded times.

| Events | Scenario | Version | LiuHaina (s) | Yannick (s) | Factor | Huize (s) | Factor |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1k | buildup | A | 0.053167 | 0.019398 | 0.365 | 0.033690 | 0.634 |
| 1k | crowded | A | 0.053010 | 0.018775 | 0.354 | 0.035456 | 0.669 |
| 1k | mixed | A | 0.007811 | 0.003497 | 0.448 | 0.005679 | 0.727 |
| 1k | sweep | A | 0.048313 | 0.018500 | 0.383 | 0.032944 | 0.682 |
| 1k | cancel_churn | A | 0.000908 | 0.000767 | 0.844 | 0.001258 | 1.385 |
| 1k | buildup | B | 0.001344 | 0.000745 | 0.555 | 0.001845 | 1.373 |
| 1k | crowded | B | 0.001128 | 0.000565 | 0.501 | 0.001670 | 1.480 |
| 1k | mixed | B | 0.001326 | 0.000771 | 0.581 | 0.001644 | 1.240 |
| 1k | sweep | B | 0.001595 | 0.000853 | 0.535 | 0.002001 | 1.255 |
| 1k | cancel_churn | B | 0.000924 | 0.000553 | 0.599 | 0.001304 | 1.411 |
| 10k | buildup | A | TO | 1.714243 | N/A | 3.241338 | N/A |
| 10k | crowded | A | TO | 1.755658 | N/A | 3.380102 | N/A |
| 10k | mixed | A | 0.706830 | 0.278713 | 0.394 | 0.445880 | 0.631 |
| 10k | sweep | A | 4.413417 | 1.604377 | 0.364 | 3.121883 | 0.707 |
| 10k | cancel_churn | A | 0.009254 | 0.007980 | 0.862 | 0.012262 | 1.325 |
| 10k | buildup | B | 0.012426 | 0.006548 | 0.527 | 0.018126 | 1.459 |
| 10k | crowded | B | 0.011798 | 0.005877 | 0.498 | 0.017173 | 1.456 |
| 10k | mixed | B | 0.013124 | 0.007538 | 0.574 | 0.016960 | 1.292 |
| 10k | sweep | B | 0.014576 | 0.007826 | 0.537 | 0.019316 | 1.325 |
| 10k | cancel_churn | B | 0.009250 | 0.005499 | 0.595 | 0.012896 | 1.394 |
| 100k | buildup | A | TO | TO | N/A | TO | N/A |
| 100k | crowded | A | TO | TO | N/A | TO | N/A |
| 100k | mixed | A | TO | TO | N/A | TO | N/A |
| 100k | sweep | A | TO | TO | N/A | TO | N/A |
| 100k | cancel_churn | A | 0.093418 | 0.077005 | 0.824 | 0.123957 | 1.327 |
| 100k | buildup | B | 0.133815 | 0.076496 | 0.572 | 0.191968 | 1.435 |
| 100k | crowded | B | 0.126068 | 0.073261 | 0.581 | 0.186491 | 1.479 |
| 100k | mixed | B | 0.130876 | 0.076563 | 0.585 | 0.170831 | 1.305 |
| 100k | sweep | B | 0.155627 | 0.092897 | 0.597 | 0.203983 | 1.311 |
| 100k | cancel_churn | B | 0.092020 | 0.056199 | 0.611 | 0.128056 | 1.392 |

A `TO` cell can include some completed seeds: all three seeds must complete before this table reports an aggregate. Inspect timing_summary.csv (`results_three/timing_summary.csv`, retained locally) for the distinction.

### Geometric mean of relative-runtime factors

Each row uses only workloads with complete aggregates for all three authors. The workload count is explicit; rows with different counts do not represent the same workload mix. A full five-workload factor is unavailable where fewer than five are included.

| Version | Events | Workloads | Included | Yannick / mine | Huize / mine | Mine |
| --- | --- | --- | --- | --- | --- | --- |
| A | 1k | 5/5 | all five | 0.451 | 0.781 | 1.000 |
| A | 10k | 3/5 | mixed, sweep, cancel_churn | 0.498 | 0.839 | 1.000 |
| A | 100k | 1/5 | cancel_churn | 0.824 | 1.327 | 1.000 |
| B | 1k | 5/5 | all five | 0.553 | 1.349 | 1.000 |
| B | 10k | 5/5 | all five | 0.545 | 1.384 | 1.000 |
| B | 100k | 5/5 | all five | 0.589 | 1.383 | 1.000 |

### Speed-up of B over A within each engine

**Speed-up = time A / time B.** Above 1 means that engine's B is faster than its A. This is a different ratio from the peer/reference runtime factors above. `N/A` means a full A or B aggregate is unavailable; no lower-bound speed-up is inferred from interrupted repeats.

| Events | Scenario | LiuHaina | Yannick | Huize |
| --- | --- | --- | --- | --- |
| 1k | buildup | 39.560 | 26.029 | 18.260 |
| 1k | crowded | 46.986 | 33.216 | 21.231 |
| 1k | mixed | 5.890 | 4.536 | 3.454 |
| 1k | sweep | 30.296 | 21.690 | 16.464 |
| 1k | cancel_churn | 0.983 | 1.385 | 0.965 |
| 10k | buildup | N/A | 261.791 | 178.827 |
| 10k | crowded | N/A | 298.717 | 196.831 |
| 10k | mixed | 53.856 | 36.976 | 26.290 |
| 10k | sweep | 302.789 | 205.009 | 161.621 |
| 10k | cancel_churn | 1.000 | 1.451 | 0.951 |
| 100k | buildup | N/A | N/A | N/A |
| 100k | crowded | N/A | N/A | N/A |
| 100k | mixed | N/A | N/A | N/A |
| 100k | sweep | N/A | N/A | N/A |
| 100k | cancel_churn | 1.015 | 1.370 | 0.968 |

### Arithmetic mean runtime on the common completed subset

These preserve the earlier overall-average view. Each value is the arithmetic mean of seed-specific five-repeat medians on the **identical completed seed configurations for all three authors**. Mean-time factors divide these displayed means; they are not means of the individual factors.

| Scope | Common / author | Excluded / author | LiuHaina (s) | Yannick (s) | Factor | Huize (s) | Factor |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A+B | 74 | 16 | 0.377115 | 0.145837 | 0.387 | 0.284245 | 0.754 |
| A | 29 | 16 | 0.888175 | 0.329421 | 0.371 | 0.622636 | 0.701 |
| B | 45 | 0 | 0.047766 | 0.027528 | 0.576 | 0.066171 | 1.385 |

The full 90-configuration mean per author is unavailable because timed-out durations are unknown. The A+B mean pools 29 A and 45 B seed configurations, so it is not equally weighted between versions. A workload marked `TO` above may still contribute a fully completed seed here. These pooled means summarize this benchmark mix, not universal code quality.

## Correctness and edge cases

| Check | Yannick | Huize | LiuHaina |
| --- | --- | --- | --- |
| Copied author tests | 124 passed (includes experimental C) | 15 passed | 60 passed (three engine modules) |
| Original 300-event trajectory checks | Agrees with LiuHaina A/B | Agrees with LiuHaina A/B | A/B agree |
| `type=[]`, fresh empty book, A and B | Rejected normally | `TypeError` escapes dispatcher | Rejected normally |
| `LIMIT side=[]`, fresh empty book, A and B | Rejected normally | `TypeError` escapes dispatcher | Rejected normally |

Test counts have different scopes and are not directly comparable. The original oracle/trajectory checking covered **300 events x 3 seeds x 5 workloads x 6 implementations**. The empty book remained empty in malformed probes; recovery after an exception on a populated book was not tested.

Huize's `lob/common.py:227,245` performs set membership before confirming `type` and `side` are strings. Arrays reach a hash lookup and raise `TypeError: unhashable type: 'list'`. Validate the field types first or use safe tuple membership, and add regression tests for rejection and unchanged state.

### Supplemental full-stream correctness

The supplemental run processed **135 engine replays** on 30 actual 10k/100k timing streams. Of these, 30 generated LiuHaina B reference records (1,650,000 events); the remaining 105 compared **3,750,000 event results directly**. This distinction avoids counting reference generation as an independent comparison. Each comparison checks SHA-256 every 1,000 events and the complete final ordered book.

**Separate correctness-worker limit: 120 seconds**, including matching, JSON serialization, hashing and file I/O. It is intentionally different from the five-second performance limit. A completed correctness check does not change an earlier timing timeout. The original timing CSV/JSONL, timing summary, memory CSV and environment file were SHA-256 checked unchanged.

| Events | Scenario | Version | LiuHaina | Yannick | Huize |
| --- | --- | --- | --- | --- | --- |
| 10k | buildup | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 10k | crowded | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 10k | mixed | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 10k | sweep | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 10k | cancel_churn | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 100k | buildup | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 100k | crowded | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 100k | mixed | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 100k | sweep | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 100k | cancel_churn | B | 3/3 reference streams | 3/3 passed | 3/3 passed |
| 10k | buildup | A | 3/3 passed | 3/3 passed | 3/3 passed |
| 10k | crowded | A | 3/3 passed | 3/3 passed | 3/3 passed |
| 10k | mixed | A | 3/3 passed | 3/3 passed | 3/3 passed |
| 10k | sweep | A | 3/3 passed | 3/3 passed | 3/3 passed |
| 10k | cancel_churn | A | 3/3 passed | 3/3 passed | 3/3 passed |

Full-run totals: **0 differing event results; 0 mismatched checkpoints; 105/105 final books equal**. Reference B rows are generation, not self-comparison passes. Intermediate full-stream book states are not individually compared.

The verification harness also passed fault-injection self-checks for altered quantity, swapped fill order and a changed final book. Incomplete/failed checks: **0**. Full status: **PASS**.

Full-check summary (`results_three/full_correctness/summary.json`, retained locally), per-replay status (`results_three/full_correctness/runs.csv`, retained locally), every checkpoint (`results_three/full_correctness/checkpoints.csv`, retained locally), harness self-checks (`results_three/full_correctness/harness_self_test.json`, retained locally).

## Memory observations

Peak traced Python allocation, MiB, from a **separate** replay at 10k events and seed 42, one pass per configuration. Pre-generated events are excluded; new book structures and transient outputs are included. Shared pre-existing input objects are not newly allocated. Full trade history is not retained. These are not process RSS or auxiliary space alone.

| Version | Scenario | LiuHaina MiB | Yannick MiB | Huize MiB |
| --- | --- | --- | --- | --- |
| A | buildup | 1.923 | 0.767 | 1.307 |
| A | crowded | 1.923 | 0.767 | 1.307 |
| A | mixed | 0.418 | 0.127 | 0.213 |
| A | sweep | 1.908 | 0.614 | 1.046 |
| A | cancel_churn | 0.006 | 0.001 | 0.002 |
| B | buildup | 3.152 | 2.178 | 2.380 |
| B | crowded | 2.589 | 1.669 | 1.901 |
| B | mixed | 0.769 | 0.592 | 0.604 |
| B | sweep | 2.679 | 1.888 | 2.044 |
| B | cancel_churn | 0.008 | 0.002 | 0.003 |

## Reading

- **Relative runtime is not speed-up.** With LiuHaina fixed at 1, a factor of 0.58 means about 58% of my runtime; 1.39 means about 39% more time. B/A improvements answer a separate question, and a large gain can reflect a slower A rather than a faster B.
- **The A implementations differ.** Yannick repeatedly scans for the next best maker. Huize scans lists and creates `(*bids, *asks)` for each duplicate-ID check, adding an O(B) reference copy. My A scans/sorts eligible makers once per event and rebuilds the active list after matching. Version labels do not imply identical baselines.
- **The B implementations differ too.** Yannick uses a fused valid-event dispatcher, compact order lists and signed sorted-price keys with best levels at list ends. Huize uses generic validation/dispatch, regular dataclass instances, per-maker helpers and sorted price lists. My B uses heaps, FIFO OrderedDict levels and an ID index, with stale-key cleanup and periodic rebuilds. All were measured unchanged.
- **Small books change the trade-off.** Cancel churn holds at most one live order, so linear scans remain tiny and extra indexes need not help. Read the actual A/B values instead of assuming every revision must be faster.
- **Explanations are from inspection.** No peer profiling or isolated ablation experiment was performed. The code observations are plausible cost sources, not measured causal contributions.
- **Measurement variation remains.** No machine-state canary or confidence interval was recorded. The next table shows the largest within-seed `(max - min) / median` over five repeats, across the three seeds, for B at 100k. Medians reduce isolated outlier influence but do not establish machine-state stability.

| Engine | buildup | crowded | mixed | sweep | cancel_churn |
| --- | --- | --- | --- | --- | --- |
| LiuHaina (reference) | 36.5% | 34.6% | 3.1% | 31.1% | 25.8% |
| Yannick Welscher | 23.6% | 11.1% | 30.8% | 135.1% | 15.0% |
| Huize Peng | 31.1% | 22.5% | 20.1% | 18.3% | 2.1% |

## Evidence retained locally

This submission consists only of `result.md`. It includes the source commit,
machine and timing protocol, complete aggregate runtime tables, comparison
factors, correctness coverage and outcomes, memory observations, and limitations.

Raw replay records, seed medians, input/source fingerprints, full-stream
checkpoint records, unit-test logs, fault-injection self-checks, and the review
harness are retained locally by the reviewer. They are not attachments to this
single-file submission. Filenames mentioned in this report identify those local
records; they are not links to files supplied in this pull request.

All submitted engines were used as unmodified snapshots. The supplemental
correctness checks ran separately and did not alter the runtime measurements.

I used OpenAI Codex to assist with the benchmark harness, code inspection,
measurements and report preparation.
