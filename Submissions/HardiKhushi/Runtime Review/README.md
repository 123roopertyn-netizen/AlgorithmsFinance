# Assignment 1 runtime review

This folder compares **HardiKhushi, LiuHaina and WelscherYannick**, using their
actual `Assignment1` baseline and revised limit-order-book implementations.
**Version A = baseline. Version B = revised.** This mapping applies to all three
students; HardiKhushi's files use the names `baseline.py` and `revised.py`.
All execution uses byte-identical copies under `sources/`. Original submissions
are read only. The user authorized committing this review folder and later
requested a GitHub pull request for it.

The original working tree already had an unfinished merge. The review-only
commit is therefore created on local branch
`runtime-review/hardi-khushi-2026-12-03` using an isolated worktree, preserving
that merge and all unrelated staged changes.

For the pull request, the same review is placed on publication branch
`runtime-review/hardi-khushi-2026-12-03-pr`, based on the course repository's
current `main`. This keeps unrelated earlier submission changes out of the PR.
`results/publication_preflight.json` records that base and the preserved merge
and index fingerprints. Runtime measurements are unchanged.

## Open the results

After the benchmark and dashboard build have finished, open `dashboard.html` in
a browser. It works offline and needs no server, packages or internet access.
`FINDINGS.md` contains the same measurements in a readable report.
`Runtime Results.txt` contains only the labeled runtime results and rankings,
including Version A, Version B and each individual workload.

Use the controls to select:

- **10,000 or 100,000 input events per complete replay.** These are stream sizes,
  not 10,000/100,000 repetitions. Events include limit orders, cancellations and
  market sells; input count is not the number of simultaneously resting orders.
- One of five workloads, or the equal-weight average of all five.
- Version B (revised), Version A (baseline), or both versions together.

The main ranking compares **Version B**, and Version A has its own rankings.
CSV exports include an explicit `assignment_version` column containing A or B.
Every complete workload uses
the median of 15 elapsed-time samples: five fresh-book repeats for each of seeds
42, 43 and 44. One full-stream warmup per seed/engine is excluded. The all-workload
time is the arithmetic mean of the five workload medians. Thus it describes a
representative replay under this chosen equal-weight workload mix. The total
for replaying all five workloads once is also exported in `rankings.csv`.

## Read the numbers correctly

**Lower milliseconds are faster.** Throughput is input events divided by full
replay time, not individual-event latency. Timings cover the public processing
method: input validation, matching, cancellations and result construction.
They exclude process startup/imports, synthetic-data generation, gzip/JSON
parsing, explicit pre-trial garbage collection, empty-book construction,
snapshot extraction and correctness checks. Normal garbage collection remains
enabled during timing.

Every engine sees identical streams from the preserved HardiKhushi generator.
`buildup`, `crowded`, `mixed`, `sweep`, and `cancel_churn` cover different book
behaviors. The generator's levels argument is 1,000; crowded workloads override
that with four prices per side. These are synthetic data, not market observations.

Each warmup or measured trial has a **10-second deadline**. If it times out, the
configuration stops and its remaining repeats are unattempted. The raw record
identifies whether the timeout occurred during warmup or measurement. A group
with fewer than the full 15 measured samples has no complete-workload median
or rank. A student/version with an incomplete workload has no overall rank.
Partial successful samples remain in the raw exports. A timeout describes a
stopped attempt, not an observed completion time.

These are elapsed wall times on this machine and Python version. OS scheduling,
other programs and workload mix affect results. Sample minimum/maximum ranges
are descriptive and are not confidence intervals. Small time differences should
not be treated as conclusive.

## Evidence and files

| File | Purpose |
|---|---|
| `dashboard.html` | Standalone interactive dashboard, built from saved results |
| `FINDINGS.md` | Rankings, all per-workload times, method and limitations |
| `Runtime Results.txt` | Plain text results with student names and explicit A/B versions |
| `results/raw_trials.jsonl` | Exact worker records, including warmups and timeouts |
| `results/raw_trials.csv` | Flattened trial table for spreadsheet analysis |
| `results/summary.csv` | Per-student/version/size/workload medians and sample counts |
| `results/rankings.csv` | Complete overall rankings, average and total times |
| `results/summary.json` | Data embedded in the dashboard |
| `results/environment.json` | Interpreter, machine, protocol and harness fingerprint |
| `results/sources.json` | Original and copied source/fixture SHA-256 fingerprints |
| `results/inputs.json` | Input parameters, paths and SHA-256 fingerprints |
| `results/correctness.json` | Worked-example assertions and per-event result digests |
| `results/verification.json` | Source/input integrity and completed-replay agreement |
| `results/benchmark.log` | Actual serial run log |
| `results/browser_qa.json` | Browser checks when completed |
| `results/review_audit.json` | Independent saved-data, median, rank and input/source audit |
| `sources/` | Unmodified source/fixture snapshots used for the measurements |
| `data/` | The 30 compressed input streams used for the common benchmark |
| `benchmark_review.py` | Preparation, isolated worker, correctness and timing harness |
| `build_dashboard.py` | Saved-results aggregation, CSV/report/dashboard build |
| `dashboard.template.html` | Editable offline dashboard template |
| `verify_review.py` | Independent data checks and optional local Chrome interaction checks |

The worked example has explicit expected fills and final orders. On five
1,000-event workloads and three seeds, all six engines must agree on every event
result and final book (90,000 event calls). Inputs must remain unchanged.
Every completed timed replay must also agree on its final canonical book and
last event result. Source and fixture hashes are verified before and after the
benchmark. Agreement between engines does not replace a full correctness proof.

## Rebuild or reproduce

Python 3.11+ on macOS/Linux is sufficient; only the standard library is needed.
Browser inspection uses the locally installed Chrome separately from timing.
From this directory, rebuilding the dashboard from saved measurements is:

```sh
python3 -B build_dashboard.py
python3 -B verify_review.py
```

The measured batch, after source preparation, is:

```sh
python3 -B benchmark_review.py --prepare
python3 -B benchmark_review.py
python3 -B build_dashboard.py
```

Those preparation/measurement commands intentionally refuse to overwrite existing
snapshots, raw results or generated inputs. For a fresh measurement, first make
a separate clean review directory next to the same student `Assignment1` folders,
containing the three scripts/templates and empty `sources/`, `data/`, `results/`
directories. Run the above commands there. Preserve the existing review as the
record of this batch. The output folder must remain directly inside HardiKhushi
so the harness locates the three source submissions correctly.

Do not run a browser, correctness checks or other competing benchmarks during
the measured batch. Exact times will vary across machines and executions.

After measurement, `python3 -B verify_review.py --browser` checks all 36 filter
combinations at each of two browser widths using the locally installed Chrome.
It also saves screenshots and the exact dashboard fingerprint. Browser checks
are separate from timing so they do not compete with the measured algorithms.
