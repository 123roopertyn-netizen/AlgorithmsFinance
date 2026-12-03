# Peer Review

Garv Sharma, Tolgahan Yildirim, and Laurin Bühler

## Verdict

Yildirim had the fastest revised order book in all eight workloads. Sharma’s revision substantially improved replay speed on mixed trading and market-sell sweeps. Sharma’s baseline retained an advantage over his revision on crowded-price and repeated add/cancel workloads.

## Runtime results

Values are median milliseconds per replay. Each cell shows **baseline A / revised B**.

| Workload | Events | Sharma A / B | Yildirim A / B | Bühler A / B |
|---|---:|---:|---:|---:|
| Mixed trading | 10,000 | 171.5 / 28.6 | 91.9 / 13.7 | 725.0 / 26.1 |
| Mixed trading | 100,000 | Stopped / 286.7 | Stopped / 144.0 | Stopped / 256.9 |
| Crowded prices | 10,000 | 22.1 / 26.1 | 707.0 / 11.6 | Stopped / 23.9 |
| Crowded prices | 100,000 | 227.9 / 278.6 | Stopped / 168.0 | Stopped / 254.9 |
| Repeated add/cancel | 10,000 | 18.9 / 22.8 | 8.6 / 10.4 | 16.2 / 21.4 |
| Repeated add/cancel | 100,000 | 190.3 / 230.0 | 82.5 / 103.3 | 162.2 / 210.3 |
| Market-sell sweep | 10,000 | 921.9 / 33.7 | 700.4 / 14.9 | Stopped / 27.9 |
| Market-sell sweep | 100,000 | Stopped / 355.8 | Stopped / 170.9 | Stopped / 275.2 |

A stopped replay was still incomplete at a checkpoint at or after the three-second budget. Budget checks occurred every 256 events, so the elapsed time at a stop could exceed three seconds. Stopped runs have no completed replay time.

## Performance review

- **Mixed trading.** At 10,000 events, Sharma’s revision was **6.0× faster** than his baseline. At 100,000 events, his revised engine finished in **286.7 ms**. Yildirim and Bühler finished in **144.0 ms** and **256.9 ms**, respectively. All three baselines hit the replay limit.
- **Crowded prices.** Sharma’s baseline caches the best prices, so a passive order can avoid scanning the opposite side for a match. At 100,000 events, his baseline completed in **227.9 ms**, ahead of Bühler’s revised engine at **254.9 ms**. Yildirim’s revised engine completed in **168.0 ms**. [Sharma’s baseline and revised engines](Assignment1/orderbook.py#L149)
- **Repeated add/cancel.** Each student’s baseline was faster than their revision at both sizes in this workload. At 100,000 events, Sharma’s baseline finished in **190.3 ms** and his revision in **230.0 ms**.
- **Market-sell sweep.** At 10,000 events, Sharma’s revision was **27.4× faster** than his baseline. At 100,000 events, the revision finished in **355.8 ms**. All three baselines hit the replay limit.

## Method and correctness checks

- The timed runs used CPython 3.12.16 on the same Windows ARM64 machine. Each workload used one seed (`42`) and identical pre-generated event dictionaries from Sharma’s Assignment 1 generator. The generator was configured with 1,000 available price levels. Its crowded workload uses four levels per side.
- Each completed implementation and workload pair had five interleaved timing repeats. The timed interval covered event replay, including validation, matching, state changes, and result construction. Generation, file I/O, parsing, and dashboard startup were outside the timed interval.
- Sharma’s full Assignment 1 suite passed **20 tests**. All six engines passed the worked example and agreed on the first 1,000 events of each stream. The three revised engines produced identical per-event results and final books across all **440,000 events**.
- Sharma’s engine and generator came from submitted commit `c424184900b46c35d9e59e25937b2ce33152fe5d`. The two peer submissions were read from local Git snapshot `57b5e64c363a14ffff9e0d2ed5dd394a0ecd29d2`. Bühler’s final Version B was B3r.
