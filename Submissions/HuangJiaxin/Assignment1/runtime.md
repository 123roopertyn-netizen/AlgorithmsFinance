# Assignment 1: runtime of my order book and my two review peers'

Jiaxin Huang. Engines reviewed and re-run on my machine: mine (HuangJiaxin), Bastian
Bundschuh (BundschuhBastian) and Bejoy Padamadan (PadamadanBejoy), each in its submitted
version from the course repository (commits `de09af3`, `a90b271`, `a2bd9a4`).

## How it was measured

* **Machine**: MacBook Air, Apple Silicon (arm64, 8 cores), macOS 26.4.1, Python 3.14.7;
  3 December 2026. All three engines on the same machine, one after another.
* **Data**: the five supplied 10,000-event files, and five 100,000-event files from the
  course generator (`generate_orders.py --events 100000 --levels 1000 --seed 42`), generated
  before timing. The same files for every engine.
* **What is timed**: replaying every event of a file through the engine's own event
  dispatcher (`process`, or `process_event` for Bejoy) on a fresh empty book. Reading and
  parsing the file happen before the timer starts. `time.perf_counter`, garbage collection
  off while timing.
* **Repeats**: one untimed warm-up, then five timed replays; the tables show the
  **median**. Each engine ran in its own Python process, so the engines cannot affect each
  other.
* **Time limit**: 120 seconds for one replay, declared in advance. A run that exceeded it
  during the warm-up is reported as **stopped**, with the number of events processed by
  then. Stopped runs are not estimated.
* **Same answers**: for every file and version that finished, all three engines returned
  identical results for every event and identical final books (compared by SHA-256 of the
  normalized results). A differential test on 40 random streams (400 events each, with
  partial fills, cancels of live, filled and unknown orders, and invalid events) found no
  difference between any of the six engines and an independent reference implementation.

## Version B (revised): median replay time in milliseconds

| File | Events | Jiaxin | Bastian | Bejoy | Jiaxin / fastest |
|---|---|---|---|---|---|
| buildup | 10,000 | 16.7 | **10.6** | 13.9 | 1.58 |
| crowded | 10,000 | 15.3 | **8.5** | 12.9 | 1.80 |
| mixed | 10,000 | 17.0 | **10.9** | 14.1 | 1.55 |
| sweep | 10,000 | 17.3 | **10.9** | 19.6 | 1.59 |
| cancel_churn | 10,000 | 13.3 | **8.6** | 10.3 | 1.55 |
| buildup | 100,000 | 162.4 | **98.6** | 139.2 | 1.65 |
| crowded | 100,000 | 161.6 | **92.2** | 136.0 | 1.75 |
| mixed | 100,000 | 165.6 | **107.2** | 150.1 | 1.54 |
| sweep | 100,000 | 184.4 | **128.7** | 169.9 | 1.43 |
| cancel_churn | 100,000 | 137.1 | **90.1** | 104.3 | 1.52 |

Fastest in bold. Bastian's version B is the fastest on every file (about 0.8 to 1.2 million
events per second). Mine takes **1.43 to 1.80 times** as long; Bejoy's 1.16 to 1.81 times.
All three grow linearly: ten times more events take about ten times as long.

## Version A (baseline): median replay time in seconds

| File | Events | Jiaxin | Bastian | Bejoy |
|---|---|---|---|---|
| buildup | 10,000 | 4.45 | **2.85** | 3.73 |
| crowded | 10,000 | 5.23 | **2.91** | 3.53 |
| mixed | 10,000 | 0.628 | **0.364** | 0.580 |
| sweep | 10,000 | 5.29 | **2.57** | 4.75 |
| cancel_churn | 10,000 | 0.0097 | 0.0107 | **0.0080** |
| buildup | 100,000 | stopped after 47,105 events | stopped after 55,297 | stopped after 50,177 |
| crowded | 100,000 | stopped after 45,057 | stopped after 55,297 | stopped after 49,153 |
| mixed | 100,000 | 84.9 | **36.9** | 73.9 |
| sweep | 100,000 | stopped after 45,057 | stopped after 56,321 | stopped after 49,153 |
| cancel_churn | 100,000 | 0.098 | 0.108 | **0.080** |

All three baselines scan a list of every active order, so their time grows with the square
of the book size. Where the book keeps growing (buildup, crowded, sweep), none finishes
100,000 events within 120 seconds. In mixed the book stays small and all three finish;
in cancel_churn the book holds at most one order and the baseline is as fast as version B.

## Why the differences

* **Bastian, version B**: a cheap accept test for well-formed events (`is_valid_fast`);
  the full validation only runs when that test is unsure. Orders are small lists
  `[qty, seq, id]`, the insert path is inlined, and the matching loop is not entered when
  the incoming order cannot cross. Least work per event of the three.
* **Bejoy, version B**: short and simple; orders are dicts, prices in a sorted list. His
  validation checks fewer fields, which keeps it cheap. A cancel removes the order from its
  deque directly, which costs the length of the queue at that price.
* **Mine, version B**: every event goes through the full validation (`validation.check`,
  many type checks) before it is processed; my Assignment 1 profile showed validation at
  58 % of the replay time. Every resting order is a Python object, and best prices come
  from heaps with lazy deletion. The heaps and lazy cleanup make individual operations
  cheap in the worst case, but the fixed cost per event is higher.
* **Version A**: Bastian keeps bids and asks in two separate lists, so finding the best
  price scans only the opposite side. Mine and Bejoy's scan one list holding both sides,
  roughly twice as much work: mine takes 1.6 to 2.3 times as long as Bastian's and
  Bejoy's 1.2 to 2.0 times (cancel_churn aside, where the book holds at most one order).

**What I take from this for my own code**: the asymptotic design was already right in all
three versions B; the gap is the constant work per event. The first fix for my version B
would be a fast accept path for valid events, as Bastian did, followed by lighter order
records.

Measurement noise: across all runs the median spread between the five repeats was 3 %.
A few single repeats were much slower (up to 85 % above the median, from other activity
on the laptop); the medians are not affected.
