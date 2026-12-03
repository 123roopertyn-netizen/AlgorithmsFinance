# Review of two Assignment 1 engines: PadamadanBejoy and AmbassaStéphaneMartin

Date of review: 2026-12-03. Reviewer: BundschuhBastian. This file is the only change in this pull request. It reports what was run and what was measured; it does not rank the submissions.

## Reviewed commits

| Item | Commit | Notes |
|---|---|---|
| `Submissions/PadamadanBejoy/Assignment1` | `a2bd9a46d4068c3c2f2bb9648e64ebfd6b1b7909` (2026-11-26, "Add report; record submitted commit") | last commit on `upstream/main` that touches the folder; engine files `orderbook/version_a.py`, `orderbook/version_b.py`, `orderbook/validation.py` |
| `Submissions/AmbassaStéphaneMartin/Assignment1` | `a27c726ff41e6c7e1856ecfe0f38ff92a93366b8` (2026-11-26, "feat: add Phase 1 dashboard and extend benchmark coverage") | last commit on `upstream/main` that touches the folder; engine file `order_book.py` (`BaselineOrderBook` = Version A, `RevisedOrderBook` = Version B) |
| Reference engine | branch `assignment1-BundschuhBastian` at `a90b27117f6a6acd7a38ab2a491a4dd50858a35d` (code commit `23b6e74`) | `lob/version_b.py` (`OrderBookB`) is the reference for all correctness checks; `lob/version_a.py` (`OrderBookA`) is the reference in the edge-case runs; `lob/` is identical on `upstream/main` |

The two folders were extracted with `git archive` from `upstream/main` (checked unchanged between the extraction and `9fc7c6c`, the head when this branch was created). `results/` and `data/benchmark/` were not extracted. Only the engine files above were read and run; the classmates' benchmark, dashboard and report scripts were not run. The engine files contain no network access, file access, `subprocess`, `os.system`, `eval` or `exec`.

## Machine and environment

- MacBook Air (Mac16,12), Apple M4, 16 GB, macOS 27.0.1.
- CPython 3.11.0 (`.venv` of the reference project). All code touching the extracted engines ran as `python -B -I`.
- Timing runs: AC power, Low Power Mode off (checked with `pmset` before each run). The 100k, 1M and cancel-heavy runs ran under `caffeinate -dims`; the 10k timing runs did not. The 10k correctness runs were done on battery power; correctness does not depend on it.

## Method

- **Isolation.** Every (engine, file) pair ran in its own child process (fork), started by the reference project's `run_limited` helper (`bench/harness.py`), with a 600 s limit per replay. No replay reached the limit.
- **Input.** Files from the reference project's `data/generated/` (`*_s42`, seed 42): the five scenarios `buildup`, `crowded`, `mixed`, `sweep`, `cancel_churn` at 10,000, 100,000 and 1,000,000 events. The 10,000-event files are decompressed-identical to the reference project's `data/*_10000.jsonl.gz` (checked for `mixed`). A file is parsed once per run, outside the timing.
- **Correctness.** Every event result and the final book of each classmate engine were compared with the reference Version B, event by event. Result adapter (needed because the formats differ): the free-text `reason` is dropped; an empty `fills` list is dropped on `cancelled`, `not_found` and `rejected` results (the reference always returns `fills: []`; the two classmate engines omit it). All other keys and values, including fill order, must be equal. The final book is compared as an ordered list (bids best to worst, then asks best to worst, FIFO inside a price); Stéphane's `inspect_book()` dictionary is joined as bids then asks. At 1,000,000 events the comparison used one 8-byte blake2b digest per normalised result (not the full results) and a digest of the final book. None of the files contains a rejected event.
- **Timing.** `time.perf_counter` around the replay loop only; fresh empty book for every replay; garbage collector on, with `gc.collect()` before each replay outside the timed region; one warm-up replay, then 5 timed replays; the median of the 5 is reported. Events per second = events / median seconds (rounded to 1,000). If the first replay had exceeded 60 s it would have been the only measurement; this did not happen.
- **Machine-state check.** At 100k, 1M and cancel-heavy, a canary (the reference Version B on `mixed_100000_s42`, same timing rules) ran before and after every block of files. The canary medians stayed within 4% across all blocks. The 10k timing runs had no canary.
- **Failed run.** The first 100k timing run stopped with a `NameError` in the review script (a missing import). It was fixed and rerun; all 100k timings below come from the rerun.
- **Not run.** Version A at 100,000 and 1,000,000 events was not run.

Data files (first 16 hex characters of the sha256 of the decompressed file; the sha256 of the `.gz` depends on the zlib version):

| scenario | 10,000 | 100,000 | 1,000,000 |
|---|---|---|---|
| buildup | `b567082aa6de1878` | `d896bbf9c330c37f` | `3213dbb38d1dbf8c` |
| crowded | `be6670a85788f954` | `2d829e7afc189233` | `5469822c3a187647` |
| mixed | `09136667f41a2996` | `615f25f55d587d7f` | `080a20c0b4c564a4` |
| sweep | `b232f56e2cd5301e` | `57e3846776029ec5` | `70387f36932b0204` |
| cancel_churn | `3a01070cf86e22cc` | `28e3c0e5aa574935` | `66d0ca8fcc7c7ccb` |
| cancel_heavy_L50 (own generator) | | | `ca50f8816585a441` (220,000 events) |
| cancel_heavy_L4 (own generator) | | | `0f870db3b62db3f1` (220,000 events) |

## Version B

### Correctness against the reference Version B

Cell = number of events whose result differs / final book equal (events compared; orders left in the final book).

| file | events | final orders | PadamadanBejoy B | AmbassaStéphaneMartin B |
|---|---|---|---|---|
| buildup_10000 | 10,000 | 10,000 | 0 differ / book equal | 0 differ / book equal |
| crowded_10000 | 10,000 | 10,000 | 0 differ / book equal | 0 differ / book equal |
| mixed_10000 | 10,000 | 1,587 | 0 differ / book equal | 0 differ / book equal |
| sweep_10000 | 10,000 | 3,938 | 0 differ / book equal | 0 differ / book equal |
| cancel_churn_10000 | 10,000 | 0 | 0 differ / book equal | 0 differ / book equal |
| buildup_100000 | 100,000 | 100,000 | 0 differ / book equal | 0 differ / book equal |
| crowded_100000 | 100,000 | 100,000 | 0 differ / book equal | 0 differ / book equal |
| mixed_100000 | 100,000 | 15,113 | 0 differ / book equal | 0 differ / book equal |
| sweep_100000 | 100,000 | 39,936 | 0 differ / book equal | 0 differ / book equal |
| cancel_churn_100000 | 100,000 | 0 | 0 differ / book equal | 0 differ / book equal |
| buildup_1000000 | 1,000,000 | 1,000,000 | 0 differ / book equal | 0 differ / book equal |
| crowded_1000000 | 1,000,000 | 1,000,000 | 0 differ / book equal | 0 differ / book equal |
| mixed_1000000 | 1,000,000 | 150,829 | 0 differ / book equal | 0 differ / book equal |
| sweep_1000000 | 1,000,000 | 400,029 | 0 differ / book equal | 0 differ / book equal |
| cancel_churn_1000000 | 1,000,000 | 0 | 0 differ / book equal | 0 differ / book equal |

### Timing: median seconds (events per second)

5 timed replays after 1 warm-up, garbage collector on.

**10,000 events**

| engine | buildup | crowded | mixed | sweep | cancel_churn |
|---|---|---|---|---|---|
| PadamadanBejoy B | 0.0092 (1,088,000) | 0.0081 (1,229,000) | 0.0096 (1,043,000) | 0.0120 (832,000) | 0.0068 (1,462,000) |
| AmbassaStéphaneMartin B | 0.0152 (659,000) | 0.0143 (701,000) | 0.0153 (652,000) | 0.0183 (546,000) | 0.0117 (854,000) |

**100,000 events**

| engine | buildup | crowded | mixed | sweep | cancel_churn |
|---|---|---|---|---|---|
| PadamadanBejoy B | 0.0904 (1,106,000) | 0.0878 (1,138,000) | 0.0969 (1,032,000) | 0.1119 (894,000) | 0.0700 (1,428,000) |
| AmbassaStéphaneMartin B | 0.1548 (646,000) | 0.1533 (652,000) | 0.1536 (651,000) | 0.1914 (522,000) | 0.1188 (842,000) |

**1,000,000 events**

| engine | buildup | crowded | mixed | sweep | cancel_churn |
|---|---|---|---|---|---|
| PadamadanBejoy B | 0.931 (1,074,000) | 0.919 (1,088,000) | 1.278 (783,000) | 1.322 (757,000) | 0.692 (1,445,000) |
| AmbassaStéphaneMartin B | 1.619 (618,000) | 1.549 (645,000) | 1.607 (622,000) | 2.135 (468,000) | 1.193 (838,000) |

Spread of the 5 timed replays, (max − min) / median: below 6% in every cell except 4: AmbassaStéphaneMartin B, mixed, 1,000,000 events, 29.6%; PadamadanBejoy B, mixed, 100,000 events, 21.9%; PadamadanBejoy B, crowded, 100,000 events, 14.1%; AmbassaStéphaneMartin B, crowded, 100,000 events, 8.4%. The reported value is the median, so one slow replay does not move it (for example AmbassaStéphaneMartin B, `mixed`, 1,000,000 events: replays of 1.59–1.65 s and one of 2.07 s).

## Stress and edge cases (Version B only)

### Cancel-heavy streams (own generator)

The two streams were made with a small generator written for this review (Python `random.Random`, seed 42); the generator script is not part of this pull request. Parameters, identical for both streams except the number of price levels:

- 20,000 `LIMIT` events first, then 200,000 events (220,000 in total).
- Each `LIMIT` picks one of `levels` price levels uniformly: bids at `5,000,000 − 100·(k+1)`, asks at `5,000,000 + 100·(k+1)`, for `k = 0 … levels/2 − 1`. Quantity is uniform on 1…10, times 1,000,000.
- Event mix after the first 20,000: 45% new `LIMIT`; 50% `CANCEL` of a uniformly random live order; 5% `CANCEL` of an id that does not exist. Bids stay below asks, so no event produces a fill.
- `cancel_heavy_L50`: `levels = 50` (about 400 live orders per price at the start). `cancel_heavy_L4`: `levels = 4` (about 5,000 live orders per price at the start). The number of live orders falls to roughly half over the run (final book sizes in the table).

| stream | events | final orders | engine | result vs reference | median s (events/s) |
|---|---|---|---|---|---|
| cancel_heavy_L50 | 220,000 | 11,003 | PadamadanBejoy B | 0 differ / book equal | 0.523 (421,000) |
| cancel_heavy_L50 | 220,000 | 11,003 | AmbassaStéphaneMartin B | 0 differ / book equal | 0.328 (671,000) |
| cancel_heavy_L4 | 220,000 | 10,516 | PadamadanBejoy B | 0 differ / book equal | 4.274 (51,000) |
| cancel_heavy_L4 | 220,000 | 10,516 | AmbassaStéphaneMartin B | 0 differ / book equal | 0.335 (657,000) |

### Edge cases

Each case ran on a fresh book. Results were compared with the reference Version A (a list scan) and Version B.

| Case | PadamadanBejoy B | AmbassaStéphaneMartin B |
|---|---|---|
| `order_id` is a list, on a `LIMIT` | `TypeError: unhashable type: 'list'` raised from `process_event` | event rejected |
| `order_id` is a dict, on a `LIMIT` | `TypeError: unhashable type: 'dict'` | event rejected |
| `order_id` is a list, on a `MARKET_SELL` | `TypeError: unhashable type: 'list'` | event rejected |
| `target_order_id` is a list, on a `CANCEL` | `TypeError: unhashable type: 'list'` | event rejected |
| 1,000 orders at one price: cancel the first / the last / the middle one, then sell | equal to the reference | equal to the reference |
| 1,000 orders at one price: cancel every second order, then sell | equal | equal |
| 1,000 orders at one price: cancel an order, add the same `order_id` again at that price, then sell (it must queue at the back) | equal | equal |
| 1,000 orders at one price: cancel 900 in random order, with partial market sells and new orders in between | equal | equal |
| 1,000 orders at one price: cancel all 1,000, cancel one again (`not_found`), then sell | equal | equal |
| time to cancel all 1,000 orders of one queue in random order (median of 7) | 4.0 ms | 1.2 ms |

In the list/dict cases the sequence was: a valid order, the bad event, a valid order, a market sell. After the exception in PadamadanBejoy B, the next events were processed normally and the final book was equal to the reference; the exception itself escapes `process_event`.

## Version A at 10,000 events

Same method, same five seed-42 10,000-event files; Version A at 100,000 and 1,000,000 events was not run.

**Correctness against the reference Version B:** PadamadanBejoy A and AmbassaStéphaneMartin A: 0 events differ and the final book is equal on all five files.

**Timing, median seconds (events per second):**

| engine | buildup | crowded | mixed | sweep | cancel_churn |
|---|---|---|---|---|---|
| PadamadanBejoy A | 1.9637 (5,000) | 1.9604 (5,000) | 0.3429 (29,000) | 2.6523 (4,000) | 0.0050 (2,005,000) |
| AmbassaStéphaneMartin A | 2.9422 (3,000) | 3.0065 (3,000) | 0.4650 (22,000) | 3.5704 (3,000) | 0.0118 (844,000) |

## Notes

- `PadamadanBejoy/Assignment1/orderbook/validation.py` does not check the type of `event_id`, `order_id` or `target_order_id` (it checks only that `order_id` / `target_order_id` are present). A list or dict id therefore reaches the dictionary lookup in `is_live` / `CancelOrder` and raises `TypeError`. This is the same gap as the crash in the edge-case table. `AmbassaStéphaneMartin/Assignment1/order_book.py` requires a non-blank string for `event_id`, `order_id` and `target_order_id`.
- No event in the data files is rejected, so the validation rules of the two engines were exercised only by the four hand-made events in the edge-case table.
- Both Version B engines matched the reference on every event and every final book in all runs above.
