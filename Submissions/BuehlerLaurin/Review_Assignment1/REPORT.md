# Peer review, Assignment 1: runtime and memory of the final Version B engines

Laurin Bühler · branch `review-a1-buehler` · measurement commit `204f1b0`

## 1. Scope

This review compares four limit-order-book engines on the same inputs, on the same machine and in the same run:

| Id | Author | Engine (as submitted, unmodified) |
|---|---|---|
| E1 | Maksim Voronkov | `order_book_v2.OrderBook` (Version B) |
| E2 | Maurice Bonacker | `lob_b_sorted.OrderBook` (sorted price list) |
| E3 | Maurice Bonacker | `lob_b_heap.OrderBook` (lazy heap); no main variant is declared, so both are measured |
| E4 | Laurin Bühler | `lob.book_b3r.OrderBookB3r` (final B = B3r) |

Laurin's Version A (`lob.book_a.OrderBookA`) serves only as the correctness oracle. The review describes what was measured. It does not grade the submissions.

## 2. Setup

**Data.** The professor's `generate_orders.py` (sha256 `ef7f3154…`) generated 45 files: 5 scenarios (buildup, crowded, cancel_churn, sweep, mixed) × 1,000 / 10,000 / 100,000 events × seeds 42, 43, 44, with levels 1000. Generation ran once, outside any timing. The generated 10,000-event seed-42 files are content-identical to the five official sample files.

**Adapters.** Every engine gets the same pre-parsed list of event dicts through its own public dispatcher: `process_event` for E1–E3, `process` for E4 and A. So every time below includes each engine's own validation and the construction of its result objects. Books are read with `inspect_book` (E1–E3) or `snapshot` (E4, A). All of them return the same row format.

**Correctness gate.** All 46 files (the 45 above plus the worked example) gave identical per-event results for all four engines: fills in order, statuses, cancelled quantities and `not_found` cancels. The books also matched at every 10 % of the stream and at the end. On the 31 files up to 10,000 events, all engines also matched Version A. No engine modified the shared input events.

**Timing.** Only the event replay is timed (`for ev in events: step(ev)`), with a fresh book per replay that is built before the timer starts. Each engine gets one untimed warm-up per cell. Each cell then has 5 repeats: every repeat is a block of replays lasting at least 0.2 s, and the time reported is per replay. The engine order rotates with each repeat. The table values are the median of the 5 repeats, followed by the median over the 3 seeds; the raw data has 900 replay blocks. **Memory.** A separate process runs one replay per engine and cell under `tracemalloc`. It reports peak traced bytes, with the preloaded events excluded. **Machine.** Windows 11, AMD64 Family 26 Model 96 (16 logical CPUs), CPython 3.13.15, commit `204f1b0`.

## 3. Results

**Runtime at 100,000 events.** Median ms per replay, with the factor vs the fastest engine in each scenario:

| Scenario | E1 Voronkov | E2 Bonacker sorted | E3 Bonacker heap | E4 Bühler B3r |
|---|---|---|---|---|
| buildup | 575.16 (1.51×) | **382.15** (1.0×) | 395.09 (1.03×) | 496.63 (1.3×) |
| crowded | 556.24 (1.56×) | **356.89** (1.0×) | 377.02 (1.06×) | 493.86 (1.38×) |
| cancel_churn | 464.5 (1.77×) | **262.2** (1.0×) | 263.89 (1.01×) | 369.59 (1.41×) |
| sweep | 660.57 (1.65×) | **401.47** (1.0×) | 426.86 (1.06×) | 531.83 (1.32×) |
| mixed | 559.86 (1.56×) | **357.77** (1.0×) | 378.98 (1.06×) | 474.72 (1.33×) |

**Throughput at 1,000 / 10,000 events**, in thousand events per second (median):

| Scenario | E1 | E2 | E3 | E4 |
|---|---|---|---|---|
| buildup | 180 / 191 | 236 / 276 | 232 / 270 | 191 / 216 |
| crowded | 193 / 199 | 338 / 321 | 302 / 313 | 216 / 236 |
| cancel_churn | 222 / 228 | 396 / 388 | 377 / 385 | 278 / 275 |
| sweep | 169 / 168 | 237 / 261 | 230 / 258 | 179 / 206 |
| mixed | 195 / 183 | 302 / 275 | 300 / 272 | 230 / 213 |

**Peak traced memory at 100,000 events**, in MiB (cancel_churn in KiB):

| Scenario | E1 | E2 | E3 | E4 |
|---|---|---|---|---|
| buildup | 24.2 | 14.2 | 14.2 | 14.9 |
| crowded | 24.4 | 12.2 | 12.2 | 12.9 |
| sweep | 18.2 | 10.0 | 10.0 | 10.6 |
| mixed | 4.3 | 3.4 | 3.3 | 3.6 |
| cancel_churn (KiB) | 2.5 | 2.9 | 3.5 | 6.3 |

## 4. Findings

- **Ranking (10,000 and 100,000 events):** E2 is fastest in all 5 scenarios at both sizes, then E3, E4 and E1. The geometric-mean factors vs the fastest engine at 100,000 are 1.0 (E2), 1.04 (E3), 1.35 (E4) and 1.61 (E1); at 10,000 they are 1.0, 1.02, 1.32 and 1.56.
- **E2 vs E3:** the two variants share one core and differ only in the price index. On the seed medians at 10,000 and 100,000 events, E3 is 0.6–6.3 % slower than E2. Single seeds (all sizes) range from −12.1 % to +16.6 %, and the faster variant changes between seeds in 7 of the 15 scenario×size cells. At this precision, there is no reliable difference between the two.
- **Scaling:** going from 10,000 to 100,000 events multiplies the replay time by 9.9–11.8 for every engine and scenario, so it is close to linear. With 1000 price levels, the price-index operations add no visible extra cost in any of these workloads.
- **Memory:** wherever the book grows, E2, E3 and E4 are close (buildup: 14.2 / 14.2 / 14.9 MiB). E1 needs clearly more (24.2 MiB on buildup, 24.4 vs 12.2 MiB on crowded). After cancel_churn, every engine is back to a few KiB, so none accumulates stale entries.

## 5. Why the gaps

A separate cProfile run (one replay per engine on buildup 100,000, seed 42; `results/profile_*.txt`) shows that the price index is not where time goes: best-price lookups take only 0.036–0.087 s. Input validation is the largest single cost in every engine. It is similar for E2, E3 and E4 (0.879 / 0.884 / 0.903 s) and higher for E1 (1.101 s), so it explains the absolute time level, not the gap between E2–E4. That gap comes from extra per-event work: E4 passes through three call layers per event and calls `isinstance` 900,000 times. E1 also makes two `all()` generator passes per event and stores each order as a dict inside a dict per level, which also explains its higher memory; E2/E3 use `__slots__` objects. Profiler overhead compresses the differences: the profiled totals are 1.615 s (E2) vs 1.728 s (E4), while the measured runtimes differ by 1.3× on this cell (1.35× geometric mean). Profile shares are therefore only indicative.

## 6. Limitations

- **Noise:** the median spread (max − min)/median is 8.5 % over all cells, but up to 127.6 % at 1,000 events (e.g. median 6.2 ms with a 4.5–12.4 ms range). Conclusions therefore rest on the 10,000- and 100,000-event cells.
- **One machine:** all results come from one machine and one Python version. Ratios between engines may shift on other CPUs or interpreters.
- **Self-reported numbers:** the timings in each author's own report were taken on a different machine with a different harness. They are not comparable to these figures and were not used here.
- **Reject paths untested:** the official data contain no invalid events, so validation and reject paths are not compared. The gate covers matching, cancels, `not_found` cancels and books.

## 7. Conclusion and reproduction

All four engines produce identical results on every tested workload and match Version A on all 31 files up to 10,000 events. At 10,000–100,000 events, Bonacker's two variants are fastest and within noise of each other; at 100,000 events, B3r needs 1.35× their time and Voronkov's v2 1.61× (geometric mean over scenarios). All engines scale linearly; validation sets the absolute time level, while the gaps between engines come from extra per-event work (call layers, type checks, per-order dicts), not from the price index.

Code, saved results and notes: <https://github.com/laurinbuehler/AlgorithmsFinance/tree/cf5d6b04eab660a249aa54e6daacd41ff9679f12/Submissions/BuehlerLaurin/Review_Assignment1> (measured at commit `204f1b0`). To reproduce, create a CPython venv (standard library only; measured with 3.13.15), then run the four phases from the repository root in PowerShell:

```powershell
py -3.13 -m venv $env:TEMP\venv-review
foreach ($phase in "data", "check", "timing", "memory") { & $env:TEMP\venv-review\Scripts\python.exe -B Submissions\BuehlerLaurin\Review_Assignment1\bench\run_review.py $phase }
```
