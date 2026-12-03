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
  other. Every repeat, the standard deviations and the memory measurements are listed in
  "All measurements" at the end.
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

**Memory is the other way round**: my version B allocates the least of the three
(15.5 MB against 21.9 and 24.9 MB on buildup with 100,000 events; 29 to 43 % less on the
100,000-event buildup, crowded and sweep files), mainly because its order records are
`__slots__` objects, which are smaller than Bejoy's dicts and than Bastian's lists plus
index tuples. Speed and memory trade against each
other here.

**What I take from this for my own code**: the asymptotic design was already right in all
three versions B; the gap is the constant work per event. The first fix for my version B
would be a fast accept path for valid events, as Bastian did, followed by lighter order
records.

Measurement noise: across all runs the median spread between the five repeats was 3 %.
A few single repeats were much slower (up to 85 % above the median, from other activity
on the laptop); the medians are not affected.

## All measurements

Every timed repeat, in the order it ran. Sample standard deviation over the five
repeats (divides by 4). Version B in milliseconds, version A in seconds.

### Version B: every repeat (ms)

| File | Events | Engine | Median | Std. dev. | Min | Max | Repeats 1 to 5 |
|---|---|---|---|---|---|---|---|
| buildup | 10,000 | Jiaxin | 16.71 | 0.29 | 16.48 | 17.19 | 17.19, 16.78, 16.51, 16.71, 16.48 |
| buildup | 10,000 | Bastian | 10.56 | 1.50 | 9.73 | 13.29 | 9.73, 9.73, 13.29, 11.51, 10.56 |
| buildup | 10,000 | Bejoy | 13.89 | 0.05 | 13.83 | 13.96 | 13.96, 13.86, 13.83, 13.89, 13.94 |
| crowded | 10,000 | Jiaxin | 15.35 | 0.15 | 15.29 | 15.67 | 15.67, 15.32, 15.35, 15.43, 15.29 |
| crowded | 10,000 | Bastian | 8.54 | 0.07 | 8.51 | 8.67 | 8.63, 8.67, 8.54, 8.53, 8.51 |
| crowded | 10,000 | Bejoy | 12.86 | 0.08 | 12.78 | 12.97 | 12.94, 12.97, 12.86, 12.78, 12.84 |
| mixed | 10,000 | Jiaxin | 16.97 | 0.03 | 16.92 | 16.99 | 16.98, 16.97, 16.96, 16.99, 16.92 |
| mixed | 10,000 | Bastian | 10.94 | 0.02 | 10.92 | 10.98 | 10.98, 10.92, 10.94, 10.95, 10.93 |
| mixed | 10,000 | Bejoy | 14.10 | 0.04 | 14.05 | 14.13 | 14.13, 14.10, 14.10, 14.05, 14.05 |
| sweep | 10,000 | Jiaxin | 17.27 | 0.02 | 17.24 | 17.30 | 17.30, 17.27, 17.26, 17.28, 17.24 |
| sweep | 10,000 | Bastian | 10.88 | 0.76 | 10.82 | 12.61 | 10.87, 10.82, 10.88, 12.61, 11.52 |
| sweep | 10,000 | Bejoy | 19.65 | 0.36 | 19.63 | 20.44 | 19.65, 19.65, 20.44, 19.63, 19.65 |
| cancel_churn | 10,000 | Jiaxin | 13.32 | 0.03 | 13.29 | 13.35 | 13.35, 13.35, 13.31, 13.32, 13.29 |
| cancel_churn | 10,000 | Bastian | 8.61 | 0.13 | 8.42 | 8.69 | 8.69, 8.61, 8.68, 8.42, 8.47 |
| cancel_churn | 10,000 | Bejoy | 10.26 | 0.04 | 10.24 | 10.32 | 10.30, 10.24, 10.32, 10.25, 10.26 |
| buildup | 100,000 | Jiaxin | 162.36 | 0.91 | 162.24 | 164.40 | 164.40, 162.24, 162.36, 162.31, 162.95 |
| buildup | 100,000 | Bastian | 98.59 | 1.48 | 95.67 | 99.59 | 98.70, 97.98, 98.59, 99.59, 95.67 |
| buildup | 100,000 | Bejoy | 139.17 | 1.16 | 138.33 | 141.33 | 139.21, 141.33, 139.17, 138.33, 138.76 |
| crowded | 100,000 | Jiaxin | 161.57 | 0.83 | 160.03 | 161.84 | 161.84, 161.65, 161.57, 160.37, 160.03 |
| crowded | 100,000 | Bastian | 92.19 | 0.50 | 91.59 | 92.96 | 92.96, 92.19, 91.59, 92.05, 92.28 |
| crowded | 100,000 | Bejoy | 136.03 | 0.61 | 134.90 | 136.42 | 135.32, 136.04, 134.90, 136.03, 136.42 |
| mixed | 100,000 | Jiaxin | 165.58 | 0.29 | 165.32 | 166.12 | 165.58, 165.32, 166.12, 165.74, 165.58 |
| mixed | 100,000 | Bastian | 107.19 | 2.93 | 106.36 | 113.40 | 106.36, 106.49, 113.40, 108.91, 107.19 |
| mixed | 100,000 | Bejoy | 150.15 | 20.84 | 143.31 | 193.62 | 143.31, 150.15, 152.51, 193.62, 145.11 |
| sweep | 100,000 | Jiaxin | 184.45 | 10.14 | 177.93 | 204.64 | 177.93, 204.64, 185.01, 184.22, 184.45 |
| sweep | 100,000 | Bastian | 128.70 | 42.14 | 123.12 | 222.74 | 123.12, 128.70, 148.57, 222.74, 124.81 |
| sweep | 100,000 | Bejoy | 169.88 | 2.48 | 166.24 | 171.35 | 166.24, 171.35, 170.80, 166.27, 169.88 |
| cancel_churn | 100,000 | Jiaxin | 137.15 | 50.83 | 135.42 | 251.34 | 135.89, 143.11, 137.15, 135.42, 251.34 |
| cancel_churn | 100,000 | Bastian | 90.14 | 1.21 | 87.66 | 90.78 | 89.54, 90.14, 90.78, 87.66, 90.28 |
| cancel_churn | 100,000 | Bejoy | 104.27 | 5.51 | 103.57 | 116.49 | 103.57, 116.49, 104.78, 104.25, 104.27 |

### Version A: every repeat (s)

| File | Events | Engine | Median | Std. dev. | Min | Max | Repeats 1 to 5 |
|---|---|---|---|---|---|---|---|
| buildup | 10,000 | Jiaxin | 4.452 | 0.239 | 4.377 | 4.925 | 4.925, 4.701, 4.452, 4.377, 4.386 |
| buildup | 10,000 | Bastian | 2.846 | 0.100 | 2.718 | 2.958 | 2.878, 2.958, 2.846, 2.736, 2.718 |
| buildup | 10,000 | Bejoy | 3.726 | 0.099 | 3.554 | 3.813 | 3.770, 3.724, 3.813, 3.726, 3.554 |
| crowded | 10,000 | Jiaxin | 5.230 | 0.231 | 4.933 | 5.499 | 5.230, 5.499, 4.976, 5.266, 4.933 |
| crowded | 10,000 | Bastian | 2.911 | 0.010 | 2.898 | 2.925 | 2.898, 2.920, 2.925, 2.911, 2.911 |
| crowded | 10,000 | Bejoy | 3.535 | 0.082 | 3.527 | 3.717 | 3.717, 3.535, 3.527, 3.548, 3.530 |
| mixed | 10,000 | Jiaxin | 0.628 | 0.001 | 0.626 | 0.629 | 0.628, 0.629, 0.628, 0.627, 0.626 |
| mixed | 10,000 | Bastian | 0.364 | 0.009 | 0.360 | 0.381 | 0.360, 0.360, 0.364, 0.381, 0.366 |
| mixed | 10,000 | Bejoy | 0.580 | 0.004 | 0.575 | 0.585 | 0.575, 0.585, 0.581, 0.579, 0.580 |
| sweep | 10,000 | Jiaxin | 5.287 | 0.069 | 5.223 | 5.410 | 5.223, 5.410, 5.275, 5.301, 5.287 |
| sweep | 10,000 | Bastian | 2.573 | 0.009 | 2.567 | 2.590 | 2.574, 2.567, 2.590, 2.572, 2.573 |
| sweep | 10,000 | Bejoy | 4.754 | 0.079 | 4.618 | 4.774 | 4.754, 4.618, 4.759, 4.620, 4.774 |
| cancel_churn | 10,000 | Jiaxin | 0.010 | 0.000 | 0.010 | 0.010 | 0.010, 0.010, 0.010, 0.010, 0.010 |
| cancel_churn | 10,000 | Bastian | 0.011 | 0.000 | 0.011 | 0.011 | 0.011, 0.011, 0.011, 0.011, 0.011 |
| cancel_churn | 10,000 | Bejoy | 0.008 | 0.000 | 0.008 | 0.008 | 0.008, 0.008, 0.008, 0.008, 0.008 |
| buildup | 100,000 | Jiaxin | stopped after 47105 of 100000 events (limit 120 s) | | | | |
| buildup | 100,000 | Bastian | stopped after 55297 of 100000 events (limit 120 s) | | | | |
| buildup | 100,000 | Bejoy | stopped after 50177 of 100000 events (limit 120 s) | | | | |
| crowded | 100,000 | Jiaxin | stopped after 45057 of 100000 events (limit 120 s) | | | | |
| crowded | 100,000 | Bastian | stopped after 55297 of 100000 events (limit 120 s) | | | | |
| crowded | 100,000 | Bejoy | stopped after 49153 of 100000 events (limit 120 s) | | | | |
| mixed | 100,000 | Jiaxin | 84.934 | 9.355 | 70.359 | 91.426 | 70.359, 72.412, 87.271, 91.426, 84.934 |
| mixed | 100,000 | Bastian | 36.931 | 0.750 | 36.728 | 38.555 | 38.555, 36.728, 37.076, 36.875, 36.931 |
| mixed | 100,000 | Bejoy | 73.895 | 3.580 | 69.007 | 79.111 | 69.007, 73.895, 79.111, 73.792, 74.410 |
| sweep | 100,000 | Jiaxin | stopped after 45057 of 100000 events (limit 120 s) | | | | |
| sweep | 100,000 | Bastian | stopped after 56321 of 100000 events (limit 120 s) | | | | |
| sweep | 100,000 | Bejoy | stopped after 49153 of 100000 events (limit 120 s) | | | | |
| cancel_churn | 100,000 | Jiaxin | 0.098 | 0.002 | 0.098 | 0.103 | 0.098, 0.098, 0.103, 0.098, 0.099 |
| cancel_churn | 100,000 | Bastian | 0.108 | 0.005 | 0.108 | 0.120 | 0.108, 0.108, 0.108, 0.108, 0.120 |
| cancel_churn | 100,000 | Bejoy | 0.080 | 0.000 | 0.080 | 0.080 | 0.080, 0.080, 0.080, 0.080, 0.080 |

### Peak traced memory of one replay (MB)

A separate run under `tracemalloc`: memory the engine allocates while replaying the
file (its book, order records and result dicts). The preloaded events, the
interpreter and native stacks are not counted. 1 MB = 10^6 bytes.

| File | Events | A: Jiaxin | A: Bastian | A: Bejoy | B: Jiaxin | B: Bastian | B: Bejoy |
|---|---|---|---|---|---|---|---|
| buildup | 10,000 | 1.926 | 0.965 | 1.926 | 2.709 | 3.513 | 3.643 |
| crowded | 10,000 | 1.926 | 0.965 | 1.926 | 1.099 | 1.819 | 2.138 |
| mixed | 10,000 | 0.308 | 0.159 | 0.308 | 0.922 | 1.065 | 1.014 |
| sweep | 10,000 | 1.541 | 0.772 | 1.541 | 2.536 | 3.194 | 3.262 |
| cancel_churn | 10,000 | 0.001 | 0.002 | 0.001 | 0.005 | 0.003 | 0.003 |
| buildup | 100,000 | stopped | stopped | stopped | 15.487 | 21.903 | 24.911 |
| crowded | 100,000 | stopped | stopped | stopped | 13.488 | 19.879 | 23.078 |
| mixed | 100,000 | 2.908 | 1.460 | 2.908 | 3.727 | 4.665 | 4.691 |
| sweep | 100,000 | stopped | stopped | stopped | 10.979 | 16.825 | 19.192 |
| cancel_churn | 100,000 | 0.001 | 0.002 | 0.001 | 0.005 | 0.003 | 0.003 |

### Correctness checks

* Result digests: 51 of 51 engine runs on finished file and version
  combinations match the other engines exactly (per-event results and final book).
* Differential test: 240 of 240 runs (6 engines x 40 random streams of 400 events) agree with the reference.

### Environment and data

* Python 3.14.7, macOS-26.4.1-arm64-arm-64bit-Mach-O, 8 cores; measured 2026-12-03 16:08 UTC.
* 5 timed repeats after one warm-up; limit 120 s per replay.
* SHA-256 of the input files:

  * `buildup_10000.jsonl.gz`: `441db8ecf37103113abfed079fbe4bdbe212bb7acbc31be0d344bab67c9b95b5`
  * `crowded_10000.jsonl.gz`: `112bc3ad120eb436e45608ef11ff804aed35aef24e43d4c10e5adda3b26577b6`
  * `mixed_10000.jsonl.gz`: `f5a027da6b31209d5e83c56bfbf8626604bb5f91e4176b784ff8a1dac1974a16`
  * `sweep_10000.jsonl.gz`: `c50755964212445574359b0fe4011f908ad2833edc900d49ecfa25948cca334f`
  * `cancel_churn_10000.jsonl.gz`: `7aef5f014e6d1e5d01cb37c7ff7b02cfcc5a30f185de8a4b33db2d32b3d9d933`
  * `buildup_100000_s42.jsonl.gz`: `3d6ffabf40ead705eccaf54c8d14aea9667f95f8bfdfe404ada38c4c18ef08ac`
  * `crowded_100000_s42.jsonl.gz`: `e96395f4d3db4ecce0cc52c5ba388db6eaefe6fdadce5d3325fa3c34da00a179`
  * `mixed_100000_s42.jsonl.gz`: `83aa4dfb3468228dd9cfad3419d54f21186df9a140aaafe42164dd08dac55424`
  * `sweep_100000_s42.jsonl.gz`: `cb15a30b8541947f8ccc45d2b6e59104cb69b18d2b617bd874f691271cc39c53`
  * `cancel_churn_100000_s42.jsonl.gz`: `d633254ec2c5e73284c58f123978dcada972bf3e80f3e4e4e2ea952458c1f5aa`
