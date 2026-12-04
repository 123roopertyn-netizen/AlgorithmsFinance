# Why I tested a payoff cutoff

At one million paths the required lab benchmark spent 182 ms in the running-sums estimator and 209 ms in Welford. Both called `exp` and `max` for every draw, including paths that expired worthless. I kept the original two versions as the assignment baselines and tested whether avoiding this work would pay off on the lecture case.

## Which versions I would use

Median milliseconds from the same experiment. Each cell gives **generation / estimation / total**. The total is timed directly and each phase is summarized separately.

| Method and choice | 100,000 paths | 1,000,000 paths |
|---|---:|---:|
| Required running sums | 28.88 / 56.04 / **81.18** | 149.75 / 178.21 / **332.29** |
| Optimized running sums: cutoff, skip zero updates, conditional payoff, bound RNG | 28.46 / 19.59 / **49.99** | 140.31 / 85.50 / **225.81** |
| Required Welford | 33.32 / 46.15 / **79.47** | 145.22 / 183.75 / **328.97** |
| Optimized Welford: cutoff and bound RNG | 21.19 / 23.29 / **44.48** | 133.53 / 135.84 / **271.32** |

**At 1M paths the optimized running-sums version was fastest overall (1.47× its baseline).** For nearly constant payoffs I would use optimized Welford (1.21× its baseline); it retains the numerically stable variance update. At 100k the fastest observed total was 31.29 ms for running sums with cutoff, zero-update skipping, bound RNG and the original `max`. The smaller runs varied substantially, even for identical generation code, so I would not maintain a separate 100k implementation on three repeats.

## What each change contributed

The following contrasts are 1M-path estimation medians in milliseconds. Each comparison holds the other settings fixed. The generators and variant order are recorded in the raw CSV.

| Change tested | Running sums | Welford | Decision |
|---|---:|---:|---|
| Cutoff alone, original generator | 178.21 → 116.08 | 183.75 → 128.80 | Keep for both. It avoids many exponential evaluations. |
| Skip zero updates after the cutoff, original generator | 116.08 → 110.10 | — | Retain in the final sums combination. Alone its effect was small and changed sign with the bound generator. With the conditional payoff and bound generator it reduced estimation from 109.38 to 85.50 ms. |
| Conditional payoff alone, original generator | 178.21 → 114.61 | 183.75 → 147.96 | Both benefit in isolation. |
| Conditional payoff added to cutoff, bound generator | 120.81 → 85.50 (with zero-update skipping) | 135.84 → 134.24 | Retain for sums. For Welford the additional 1.60 ms estimation gain did not improve total time (271.32 → 278.39 ms), so keep the simpler positive-side `max`. |

Binding `random.Random(seed).random` once affects generation only. Across the ten estimator configurations per generator, the median of all generation repeats fell from **148.93 to 138.55 ms at 1M** and **33.51 to 27.57 ms at 100k**. These pooled comparisons describe generation; the table above uses three repeats per individual configuration. Small differences between end-to-end medians are sensitive to run order and machine load.

## Correctness and reproduction

The zero-payoff cutoff is `(log(K / S0) - drift) / vol`. We check the actual floating-point terminal price at the cutoff once. If it exceeds the strike or the cutoff cannot be evaluated safely, the optimized function delegates to the original. Otherwise monotonicity permits skipping the exponential for draws at or below it. Running sums counts every draw, including skipped zeros. Welford updates its mean and squared deviations even when the payoff is zero. Both accept one-shot iterators and use constant auxiliary space. Only the benchmark stores a list to separate generation from estimation.

All **20 configurations passed the same 11 tests**. For 10 option parameter sets, estimates and standard errors matched the corresponding original exactly on the computed cutoff, eight adjacent floating-point values in either direction, nearby offsets and mixed streams. Each timed and warm-up result also matched its original exactly. Both generators yielded the identical seed-42 stream at both sizes, including all one million draws.

From the Class6 folder run `python -B optimization/experiment.py optimization/repeat.csv`. CPython 3.12.14, Windows, Intel Core Ultra 9 285H. Each size used one full warm-up and three timed repeats per configuration, sequentially in a deterministic shuffled order. The clock covers generation of the list and pricing, excluding correctness checks, cleanup and file I/O. See `raw.csv` for the 120 timed runs and `medians.csv` for each phase of all 40 size/configuration combinations. `optimized.py` contains only the two recommended pricers and their generator. AI assisted with implementing the comparisons and summarizing measured trade-offs.
