# Assignment 1, peer runtime comparison: Yildirim (benchmark) vs. Bühler and Voronkov

Tolgahan Yildirim, 3 December 2026.

I reran the limit-order-book implementations of my two matched peers, Laurin
Bühler and Maksim Voronkov, on the same event streams as my own, and report
their runtime relative to mine (mine = benchmark, factor 1).

## Summary

- **Version B (price levels, heaps, order index).** Laurin's B is 1.6 to 2.0
  times slower than mine, Maksim's 2.0 to 2.3 times (geometric mean over the
  five scenarios, 10k and 100k events).
- **Version A (list-based baseline).** Laurin's A is 4.7 times slower than
  mine, Maksim's 6.8 times (10k events).
- **B against A.** On scenarios where the book grows (buildup, crowded,
  sweep), B is 49 to 68 times faster than A for me, 115 to 186 times for
  Laurin and 168 to 211 times for Maksim, at 10k events. On mixed the gain is
  8 to 30 times. On cancel_churn, where the book stays almost empty, A is
  slightly faster than B for all three.
- **Correctness.** Every run of all six books produced the same results as my
  version B, event by event (status, fills in order, residual quantity), and
  the same final book.

## Code under test

All code is taken unchanged from `upstream/main` at commit `9fc7c6c`.

| Student | Version A | Version B | Dispatcher |
|---|---|---|---|
| Yildirim (benchmark) | `YildirimTolgahan/Assignment1/book_a.py` | `book_b.py` | `ProcessEvent` |
| Bühler | `BuehlerLaurin/Assignment1/01_code/lob/book_a.py` | `book_b3r.py` (his final B, `METHODS[("lob","B")]`) | `process` |
| Voronkov | `VoronkovMaksim/Assignment 1/20_Code/order_book_v1.py` | `order_book_v2.py` | `process_event` |

## Method

- **Streams.** The five supplied scenarios (buildup, crowded, mixed, sweep,
  cancel_churn), seed 42, 1,000 price levels, generated with the course's
  `generate_orders.py` at 10,000 and 100,000 events. Each stream has the same
  content as the copies Laurin (`06_data/supplied`, 10k) and Maksim
  (`10_Data/full_benchmark_inputs`, 100k) used themselves.
- **Timing.** Every run is a fresh Python interpreter. The file is read and
  parsed before the clock starts. The clock (`time.perf_counter`) covers only
  the loop that passes each parsed event to the book's own dispatcher and
  keeps the returned result. All three books receive the same parsed events
  through the same loop.
- **Repeats.** Five runs per cell; the table shows the median.
- **Scope.** Version A at 100k events was not run: my own A needs more than a
  minute on three of the five scenarios, and Laurin reports more than 600 s.
- **Correctness check** (after the clock stops). Each result is reduced to
  (status, fills as maker/taker/price/quantity, unfilled or cancelled
  quantity) and hashed in a chain; the hash after every 1,000 events and the
  hash of the final book are compared with my version B. Rejection reasons
  are not compared; none of the streams contains an invalid event.
- **Machine.** Windows 11, Intel Core (family 6, model 140), 8 logical cores,
  on mains power, CPython 3.13.12. Absolute times depend on the machine; the
  factors are the result. A first attempt on battery power ran 2 to 3 times
  slower and was discarded.

## Results

Median seconds. Factor = peer's time / my time for the same version and
stream; above 1 means slower than mine.

| Events | Scenario | Version | Yildirim (s) | Bühler (s) | Factor | Voronkov (s) | Factor |
|---:|---|---|---:|---:|---:|---:|---:|
| 10k | buildup | A | 2.093 | 10.528 | 5.03 | 13.097 | 6.26 |
| 10k | crowded | A | 1.566 | 9.639 | 6.16 | 12.691 | 8.11 |
| 10k | mixed | A | 0.234 | 1.240 | 5.29 | 2.094 | 8.94 |
| 10k | sweep | A | 1.667 | 9.385 | 5.63 | 17.887 | 10.73 |
| 10k | cancel_churn | A | 0.017 | 0.043 | 2.56 | 0.051 | 3.02 |
| 10k | buildup | B | 0.031 | 0.057 | 1.84 | 0.062 | 2.02 |
| 10k | crowded | B | 0.031 | 0.055 | 1.78 | 0.075 | 2.44 |
| 10k | mixed | B | 0.031 | 0.065 | 2.11 | 0.070 | 2.29 |
| 10k | sweep | B | 0.034 | 0.082 | 2.43 | 0.090 | 2.65 |
| 10k | cancel_churn | B | 0.025 | 0.047 | 1.89 | 0.055 | 2.20 |
| 100k | buildup | B | 0.489 | 0.682 | 1.39 | 0.850 | 1.74 |
| 100k | crowded | B | 0.391 | 0.634 | 1.62 | 0.791 | 2.02 |
| 100k | mixed | B | 0.355 | 0.621 | 1.75 | 0.791 | 2.23 |
| 100k | sweep | B | 0.487 | 0.685 | 1.41 | 0.902 | 1.85 |
| 100k | cancel_churn | B | 0.253 | 0.484 | 1.91 | 0.564 | 2.22 |

Geometric mean of the factors over the five scenarios:

| | Bühler | Voronkov |
|---|---:|---:|
| A, 10k | 4.73 | 6.81 |
| B, 10k | 1.99 | 2.31 |
| B, 100k | 1.60 | 2.00 |

Speed-up of B over A within each student's own code (time A / time B, 10k):

| Scenario | Yildirim | Bühler | Voronkov |
|---|---:|---:|---:|
| buildup | 67.9 | 186.1 | 210.9 |
| crowded | 50.8 | 175.6 | 168.4 |
| sweep | 49.4 | 114.5 | 199.8 |
| mixed | 7.6 | 19.1 | 29.7 |
| cancel_churn | 0.7 | 0.9 | 0.9 |

## Reading

- The B/A speed-ups are larger for Laurin and Maksim than for me because
  their A is slower, not because their B is faster. Laurin's own report gives
  21 to 186 times at 10k, consistent with the 19 to 186 here.
- All three A versions scan lists of resting orders, so their cost per event
  grows with the book. Maksim's A keeps bids and asks in one list and scans
  it again for the duplicate-identifier check on every submission; it is the
  slowest on sweep (10.7 times mine).
- The three B versions share the same structure, so the remaining factor of
  about 2 is most likely constant per-event overhead (validation, building
  the result, object layout). It shrinks from 10k to 100k on the scenarios
  where the book grows.
- I did not profile the peers' code; the explanations above come from reading
  it, not from measurement.

I used Claude Code to write the benchmark harness and to run the measurements.
