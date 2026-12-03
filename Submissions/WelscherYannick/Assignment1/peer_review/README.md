# Peer review: Version B of three Assignment 1 limit order books

> **Added on 3 December 2026, after the Assignment 1 deadline (26 November 2026, 18:00). Not part of
> the graded submission.** The graded state of `Submissions/WelscherYannick/Assignment1/` is commit
> `d61cd1f644b02b8aca531d40deb5cd364a8d6390`. This folder only adds files under `peer_review/`; no other
> file of any submission was changed. The assignment says that no peer audit is required, so this
> review is voluntary.

## At a glance

| Item | Result |
|---|---|
| Question | How do the revised implementations (Version B) of three submissions compare in correctness, speed and memory when run on the same machine and inputs? |
| Reviewed | Version B of `Submissions/WelscherYannick/Assignment1`, `Submissions/SharmaGarv/Assignment1` and `Submissions/PengHuize/Assignment1`. Version A was not measured. |
| Reviewer | Yannick Welscher, who is also the author of one of the three submissions (see [Conflict of interest](#conflict-of-interest)) |
| Code state | `cogeorg/AlgorithmsFinance` main at `be92fd501991ebf8aca829cf92981a21e28e5281`. No reviewed file was edited; everything ran from temporary copies. |
| Own tests | All three own test suites pass unchanged: WelscherYannick 124 of 124, SharmaGarv 20 of 20, PengHuize 15 of 15. |
| Equivalence | The three engines return identical results for every event (status, unfilled quantity, ordered fills) and identical final books on all 11 checked streams, up to 1,000,000 events and 390,558 fills. |
| Replay time | WelscherYannick is fastest in all 27 configurations. Time relative to WelscherYannick (geometric mean): SharmaGarv 2.53× (range 1.28–3.10), PengHuize 2.47× (range 1.77–3.06). Throughput at 100,000 events: WelscherYannick 1.38–2.59 M, SharmaGarv 0.59–0.91 M, PengHuize 0.63–1.08 M events/s. |
| Latency per event | Median per event at 100,000 events: WelscherYannick 0.46–0.54 µs, SharmaGarv 1.25–1.54 µs, PengHuize 1.04–1.38 µs. 99th percentile: WelscherYannick 0.67–3.88 µs, SharmaGarv 1.71–10.71 µs, PengHuize 1.46–5.88 µs. |
| Memory | Book bytes per resting order at 100,000 events: WelscherYannick 210–252 B, PengHuize 233–275 B, SharmaGarv 306–351 B. |
| Large market sell | Selling the whole bid side of a 100,000-event book (49,988 fills over 1,000 prices): WelscherYannick 30.6 ms, PengHuize 42.0 ms, SharmaGarv 69.7 ms. |
| Machine-readable results | [`results/summary.json`](results/summary.json) (schema `peer_review_summary/1`); all tables: [`results/comparison.md`](results/comparison.md) |
| Reproduce | `sh Submissions/WelscherYannick/Assignment1/peer_review/scripts/run_peer_review.sh` (about 10 minutes) |

## Targets

| Submission | Folder | Last commit touching the folder on main | Submitted commit stated by the author | Engine files measured (SHA-256) |
|---|---|---|---|---|
| WelscherYannick | `Submissions/WelscherYannick/Assignment1/` | `d2649424eccd36ff5de1c045d6122ad4633b6231` | `d61cd1f644b02b8aca531d40deb5cd364a8d6390` (README, "Code version and submitted commit") | `lob/book_b.py` `b3826673…4b50b`, `lob/common.py` `9efc130f…120e2` |
| SharmaGarv | `Submissions/SharmaGarv/Assignment1/` | `548b838a1170110e4320be8a77b660a5b1556867` | `c424184900b46c35d9e59e25937b2ce33152fe5d` (`SUBMITTED_COMMIT.txt`) | `orderbook.py` `ba4b2dc3…ec98b9` |
| PengHuize | `Submissions/PengHuize/Assignment1/` | `085663d29f2906d10088d10fe3fa6f06ee7442d5` | `c23d8286ba75d1cc0b64d65b686b480049753884` (`SUBMISSION_COMMIT.txt`) | `lob/optimized.py` `f6f25742…83d9`, `lob/common.py` `5f66837d…2a93`, `lob/__init__.py` `051eebb7…8bf9` |

All three submissions ship the same course generator `generate_orders.py`
(SHA-256 `ef7f31545addf576e6071cc20a5930f3e2ed93bfef96d4968150fad763d7fe7d`), so the same seed gives the
same input stream for all three.

**Environment:** Apple M4 Pro (14 cores, 24 GB), macOS 26.5.1 (`macOS-26.5.1-arm64-arm-64bit-Mach-O`), CPython 3.13.15, standard
library only, run on 3 December 2026. The authors measured on other machines (SharmaGarv: Windows on
Snapdragon ARM, Python 3.15.2; PengHuize: macOS, Python 3.9.6), so their committed numbers are not
compared directly; everything below was measured in one session on the machine above.

## How to reproduce

```sh
# from the repository root; Python 3.11+ standard library only
sh Submissions/WelscherYannick/Assignment1/peer_review/scripts/run_peer_review.sh
```

The script:

1. copies the three submission folders to a temporary directory, so nothing inside `Submissions/` is
   written to (SharmaGarv's `results/` is moved aside in the copy, as his README asks before a rerun);
2. generates the inputs once with WelscherYannick's `bench/make_data.py`, which calls the course
   generator and checks that the 10,000-event seed-42 files are byte-identical to the supplied samples;
3. runs each submission's own tests and own benchmark code with Version B only, then the same harness
   for all three engines (one fresh process per engine), strictly one after another;
4. writes everything to `peer_review/results_rerun/` (git-ignored), so the committed `results/` stay
   unchanged, replaces local paths with placeholders and deletes the temporary copies.

`DATA_DIR=<folder>` reuses already generated inputs. Absolute times depend on the machine; the ratios
between the engines are the transferable result.

## What was run, in this order, never in parallel

| # | Step | Command or function (unchanged code) | Result | Output in `results/` |
|---|---|---|---|---|
| 1 | Inputs | WelscherYannick `python3 bench/make_data.py` | 49 input files; the five 10,000-event seed-42 files are byte-identical to the supplied samples | `run_log.txt` |
| 2 | WelscherYannick tests | `python3 -m unittest discover -s tests -t .` | 124 of 124 pass | `tests_welscher.txt` |
| 3 | WelscherYannick benchmark, B only | `bench/run_timing.py` `run_config("B", …)` (fresh process, parse + warmup + 5 repeats, 120 s limit), `bench/run_latency.py` `measure("B", …)`, `bench/run_memory.py --worker B …` | 47 of 47 timing configurations complete (including 1,000,000 events), 30 latency and 30 memory runs complete | `own_welscher_B.json` |
| 4 | SharmaGarv tests | `python3 -B -m unittest discover -s tests -v` | 20 of 20 pass | `tests_garv.txt` |
| 5 | SharmaGarv benchmark, B only | his `benchmark.launch(["--worker", "stream", "--version", "B", …])` for his 45-configuration grid and his 1,000,000-event buildup attempt, then his `summarize()` (3 s phase budget, 90 s / 45 s watchdogs) | 45 of 45 grid configurations complete; 1,000,000-event attempt: 5 of 5 replays and the latency run complete, the memory phase stopped by his 3 s budget | `own_garv_B_raw.jsonl`, `own_garv_B_summary.json` |
| 6 | PengHuize tests | `python3 -m scripts.check_correctness` | 15 of 15 pass | `tests_huize.txt`, `own_huize_B_correctness.json` |
| 7 | PengHuize benchmark, B only | `python3 -m scripts.benchmark --versions B --event-counts 1000 10000 100000 --seeds 42 43 44 --repeats 5 --time-limit 3 …` | 45 of 45 configurations complete (replay, instrumented latency, memory) | `own_huize_B_full_results.csv`, `own_huize_B_environment.json` |
| 8 | PengHuize latency detail, B only | `python3 -m scripts.benchmark_latency_detail --events 10000 --seed 42 --scenarios mixed buildup --versions B …` | complete | `own_huize_B_latency_detail.csv` |
| 9–11 | Same harness | `scripts/neutral_b.py` for WelscherYannick, SharmaGarv, PengHuize | complete for all three engines | `same_harness_*.json` |
| 12 | Tables | `scripts/compare.py` (reads the saved files only) | – | `comparison.md`, `summary.json` |

**Not run:** Version A of any submission; each submission's own large-liquidation experiment (the
three use different books, so their numbers would not be comparable, and PengHuize's script has no
version filter; a common large sell is part of the same harness instead); WelscherYannick's Version C
experiment, mutation check and profiling; SharmaGarv's `diagnostics()`, which covers both versions.

## Same-harness method (`scripts/neutral_b.py`)

* **Engines** are imported unchanged and called only through their public entry point:
  WelscherYannick `lob.book_b.BookB().process(event)`, SharmaGarv `orderbook.RevisedBook().process(event)`,
  PengHuize `lob.make_book("B").process_event(event)`. Book inspection: `inspect_book()`, `inspect()`,
  `inspect_book()`.
* **Inputs**: every file is parsed once with `gzip` + `json` outside timing; all engines receive the
  identical event dicts.
* **Replay**: `for event in events: entry(event)`, timed with `time.perf_counter`; 1 warmup + 5 timed
  replays, each on a fresh empty book after `gc.collect()`; the median is reported. Garbage collection
  stays enabled. Configurations: 5 scenarios × 1,000 / 10,000 / 100,000 events (seed 42), 100,000 events
  for seeds 43 and 44, and 1,000,000 events for `buildup` and `mixed` (seed 42): 27 in total.
* **Latency**: `time.perf_counter_ns` around each call on 100,000 events (seed 42) after a warmup on a
  separate book with a 2,000-event prefix; nearest-rank percentiles (value at rank ⌈p·n⌉).
* **Memory**: `tracemalloc` starts after the input is loaded; the replay discards each result; after
  `gc.collect()` the current traced bytes are the book. Id strings and ints created by the JSON parser and
  kept by the book are therefore not counted for any engine. Bytes per order = book bytes / resting orders.
* **Large market sell**: the book is built by replaying `buildup` with 100,000 events (seed 42, 1,000 or
  4 prices per side; not timed). Then one `MARKET_SELL` for 10 % (rounded up) or 100 % of the resting bid
  quantity is timed through the entry point, which includes matching, state updates and building the fill
  list. 1 warmup + 5 trials, each on a freshly built book.
* **Equivalence**: for each event, the digest input is (status, unfilled quantity, ordered fills as
  maker, taker, price, quantity) or, for cancels, (status, cancelled quantity); a SHA-256 runs over the
  whole stream. The final canonical book (order id, side, price, quantity, arrival rank) gets a second
  digest. Streams: 10,000 and 100,000 events of all five scenarios plus `mixed` with 1,000,000 events (seed 42).
* Each engine runs in its own fresh Python process (`python3 -I`), in the order WelscherYannick,
  SharmaGarv, PengHuize.

## Results: same harness

All tables with every configuration: [`results/comparison.md`](results/comparison.md). Raw repeats:
`results/same_harness_*.json`.

**Equivalence.** 11 of 11 streams give identical per-event results and identical final books for all three
engines (10,000 and 100,000 events of each scenario and `mixed` with 1,000,000 events, seed 42).

**Replay time** (median of 5, ms; ratio = time / WelscherYannick's time):

| scenario | events | WelscherYannick | SharmaGarv | PengHuize |
|---|---|---|---|---|
| buildup | 100,000 | 62.83 | 141.86 (2.26×) | 146.32 (2.33×) |
| crowded | 100,000 | 53.65 | 131.21 (2.45×) | 147.55 (2.75×) |
| mixed | 100,000 | 55.55 | 138.41 (2.49×) | 126.35 (2.27×) |
| sweep | 100,000 | 72.52 | 168.81 (2.33×) | 158.88 (2.19×) |
| cancel_churn | 100,000 | 38.60 | 109.99 (2.85×) | 92.23 (2.39×) |
| buildup | 1,000,000 | 1,293.43 | 1,657.26 (1.28×) | 2,285.71 (1.77×) |
| mixed | 1,000,000 | 633.46 | 1,456.65 (2.30×) | 1,339.36 (2.11×) |

Seeds 43 and 44 (100,000 events) and the 1,000- and 10,000-event streams show the same ordering; over all
27 configurations the geometric-mean ratio is 2.53× for SharmaGarv and 2.47× for PengHuize.

**Latency per event** (100,000 events, seed 42, ns):

| scenario | p50 W | p50 G | p50 H | p99 W | p99 G | p99 H |
|---|---|---|---|---|---|---|
| buildup | 541 | 1,458 | 1,375 | 3,333 | 5,333 | 4,250 |
| crowded | 459 | 1,375 | 1,333 | 1,250 | 1,834 | 1,750 |
| mixed | 542 | 1,458 | 1,375 | 2,083 | 5,542 | 3,958 |
| sweep | 541 | 1,542 | 1,375 | 3,875 | 10,708 | 5,875 |
| cancel_churn | 458 | 1,250 | 1,042 | 667 | 1,709 | 1,458 |

W = WelscherYannick, G = SharmaGarv, H = PengHuize. The timer resolution is about 42 ns.

**Memory of the book after the replay** (`tracemalloc`, 100,000 events, seed 42):

| scenario | resting orders | WelscherYannick | SharmaGarv | PengHuize |
|---|---|---|---|---|
| buildup | 100,000 | 20.96 MB (209.6 B/order) | 30.63 MB (306.3 B/order) | 23.32 MB (233.2 B/order) |
| crowded | 100,000 | 21.26 MB (212.6) | 30.86 MB (308.6) | 23.67 MB (236.7) |
| mixed | 15,113 | 3.81 MB (252.3) | 5.31 MB (351.3) | 4.15 MB (274.9) |
| sweep | 39,936 | 8.66 MB (216.8) | 12.53 MB (313.8) | 9.59 MB (240.0) |
| cancel_churn | 0 | 648 B | 1,696 B | 1,224 B |

MB = 10⁶ bytes. After cancellation churn none of the three engines keeps stale entries (book below 2 KB
with no resting orders).

**One large market sell** (median of 5 trials, ms; book built by replaying `buildup` with 100,000 events, seed 42):

| prices per side | sale | fills | WelscherYannick | SharmaGarv | PengHuize |
|---|---|---|---|---|---|
| 1,000 | 10 % | 4,990 | 3.61 | 7.20 | 4.32 |
| 1,000 | 100 % | 49,988 | 30.56 | 69.69 | 42.04 |
| 4 | 10 % | 4,950 | 2.61 | 5.91 | 3.64 |
| 4 | 100 % | 49,863 | 26.85 | 55.76 | 34.83 |

## Results: each submission's own benchmark code, Version B only

Each submission's own measurement code, restricted to Version B, gives the same picture. Replay median
of 5 (ms, seed 42):

| scenario | events | WelscherYannick | SharmaGarv | PengHuize |
|---|---|---|---|---|
| buildup | 100,000 | 57.92 | 150.72 | 148.57 |
| crowded | 100,000 | 59.29 | 137.90 | 146.45 |
| mixed | 100,000 | 53.46 | 142.22 | 133.92 |
| sweep | 100,000 | 69.36 | 189.18 | 183.38 |
| cancel_churn | 100,000 | 37.75 | 114.55 | 94.98 |
| buildup | 1,000,000 | 1,414.16 | 1,777.19 | not in protocol |

* Own-code medians are 0.87–1.16 times the same-harness medians for the same configuration (78 pairs), so the
  harness differences matter little: WelscherYannick uses a fresh process per configuration; SharmaGarv a fresh
  worker process with a deadline check every 256 events; PengHuize one process for all configurations with a
  deadline check every 1,000 events.
* SharmaGarv's 1,000,000-event attempt completed its 5 replays; its `tracemalloc` phase was stopped by his own
  3 s phase budget (`own_garv_B_raw.jsonl`).
* PengHuize's own latency run is instrumented (operation counters on) by design, so it is not comparable with the
  uninstrumented latency above. His protocol has no 1,000,000-event run.
* All seeds, latency and memory values of the own runs: `results/own_*`.

## Code observations: why the constant factors differ

All three Version B engines use the same main data organisation: a dict from order id to the order, and
one `OrderedDict` FIFO queue per price. For these workloads they have the same asymptotic costs (O(1)
expected per cancel and per fill; a new price level costs O(log P) with a sorted list or heap). The
measured differences are therefore constant factors. The points below are from reading the code; their
individual contributions were **not** measured one by one.

| | WelscherYannick | SharmaGarv | PengHuize |
|---|---|---|---|
| Order representation | 4-item list `[qty, side, price, seq]` | dict with 5 keys (`orderbook.py` line 95) | `@dataclass Order` without `slots` (`lob/common.py` lines 14–21) |
| Best price | sorted key lists, best key last (`list.pop()` removes the best level) | one heap per side with lazy deletion; `_clean` runs after every add and remove and rebuilds the heap when it exceeds 2P + 32 entries (`orderbook.py` lines 217–226) | sorted price lists with `bisect`; best bid `prices[-1]`, best ask `prices[0]` (`lob/optimized.py` line 32) |
| Validation and dispatch | `process()` validates and applies well-formed events inline and falls back to the shared validating code for anything else (`lob/book_b.py` line 57 ff.) | `process()` builds a new dict of three bound methods for every event before dispatching (`orderbook.py` lines 51–56), then `_public` → `_execute` → `validate` | `process_event` → `_validation_error` with `isinstance(event, Mapping)` (an abstract-base-class check) and helper calls per event (`lob/common.py` lines 50, 216–217) |
| Hot-path extras | – | `self.count(...)` method calls for optional counters on every fill, heap push and pop | `if self.instrument:` checks in `process_event`, `_record_match_work` and `_best_order` (`lob/common.py` lines 65, 157; `lob/optimized.py` line 27); a new `Order` object for every incoming limit, also when it fills completely (`lob/common.py` line 75) |

One observation about Version A, from code reading only (Version A was not measured here): SharmaGarv's
`BaselineBook` shares the base class's dict index for the duplicate-id check and keeps cached best
prices, so a non-crossing limit order costs O(1) there. Its A/B ratios are therefore not comparable with
those of a pure list-scan baseline such as WelscherYannick's.

## Limitations

* One machine, one session, medians of 5. Seeds 43 and 44 are included at 100,000 events and show the
  same ordering.
* Version B only; nothing here says anything about the authors' Version A measurements or their
  liquidation and queue-concentration experiments.
* The latency maxima are single events (milliseconds, consistent with garbage-collection pauses) and are
  not a basis for comparison.
* `tracemalloc` counts Python allocations only, not interpreter overhead or freed-but-cached memory.
* At 1,000,000 `buildup` events the gap narrows (SharmaGarv 1.28×, PengHuize 1.77×). From 100,000 to 1,000,000 events WelscherYannick's time grows ×20.6 (62.8 ms → 1,293 ms), SharmaGarv's ×11.7 and PengHuize's ×15.6. WelscherYannick's REPORT attributes about 37 % of its own growth to Python's cyclic garbage collector; why the other two engines grow less was not investigated.

## Conflict of interest

The reviewer is the author of the WelscherYannick submission, which is the fastest engine in this
comparison. To keep the comparison fair: all three engines were run unchanged through their public entry
point in one identical harness; the harness and every raw result are in this folder; and each
submission's own benchmark code, run with Version B only, gives the same picture (own-code medians are
0.87–1.16 times the same-harness medians for the same configuration).

## AI usage

This review was prepared with Claude Code (Anthropic) in one session at the reviewer's request. The
reviewer asked to run the three submissions unchanged, to restrict the measurement to Version B, to
compare the results, and to place them here. The assistant wrote the scripts in `scripts/` and this text.
All numbers come from the files in `results/`, which `scripts/compare.py` reads without rerunning any
measurement.

## Files

| Path | Content |
|---|---|
| `README.md` | This review |
| `scripts/run_peer_review.sh` | Runs everything in order (copies, inputs, tests, own benchmarks, same harness, tables) |
| `scripts/neutral_b.py` | Same harness for one engine (replay, latency, memory, large sell, equivalence digests) |
| `scripts/own_welscher_b.py` | WelscherYannick's own benchmark functions with Version B only |
| `scripts/own_garv_b.py` | SharmaGarv's own `launch()` workers with Version B only |
| `scripts/compare.py` | Builds `comparison.md` and `summary.json` from the saved files |
| `results/summary.json` | Machine-readable key results (submissions, environment, equivalence, replay, latency, memory, large sell, own-code results) |
| `results/comparison.md` | All comparison tables |
| `results/same_harness_*.json` | Raw same-harness results per engine, including every repeat |
| `results/own_welscher_B.json` | WelscherYannick's own timing, latency and memory output, Version B |
| `results/own_garv_B_raw.jsonl`, `results/own_garv_B_summary.json` | SharmaGarv's own raw records and summary, Version B |
| `results/own_huize_B_*.csv`, `results/own_huize_B_*.json` | PengHuize's own results, environment and correctness, Version B |
| `results/tests_*.txt` | Output of each submission's own test suite |
| `results/run_log.txt` | Log of the run (commands, return codes, durations; local paths replaced) |
