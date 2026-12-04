# Class 6 Monte Carlo call pricing

Two one-pass estimators price a European call with `S0 = K = 100`, `r = 0.04`, `sigma = 0.20` and `T = 1`. The first uses running sums; Welford’s revision updates squared deviations around the running mean to avoid loss of precision when payoffs are nearly constant. Both accept any iterable of normal draws and use constant auxiliary memory.

## Reproduce

Run from the `Class6` folder. Only the Python standard library is required. Measurements used CPython 3.12.14 on Windows with an Intel Core Ultra 9 285H.

```powershell
python -B -m unittest -v
python -B -c "import unittest, price_call as p; p.price_call_mc = p.price_call_mc_welford; unittest.main(module='test_price_call', verbosity=2)"
python -B benchmark.py
python -B benchmark.py runtime
```

The first two commands run the same tests against each pricer. The third writes the [grid comparison](grid_accuracy.csv); the fourth combines it with all raw runtime repeats in the [submission CSV](results.csv).

## Correctness and grid results

Before pricing was implemented, the three generator tests passed and the eight pricing tests errored on missing functions. Both finished pricers passed all 11 unchanged tests. The five lecture draws gave discounted payoffs of 12.24976, 0, 36.23404, 1.94092 and 0, a mean of **10.084945** and a standard error (SE) of **6.921701**. Across 200 seeds at 1,000 draws, **188** intervals contained the slide reference of **9.9251** (Black–Scholes: 9.92505372).

Across 10 to 100,000 paths, the fitted log–log absolute-error slopes were **−0.9406 for the midpoint grid** and **−0.4347 for seed-42 random draws**. Grid error fell at every size. Random error rose at 1,000 and 100,000; one seed gives a descriptive slope. The grid has no seed, and its reported SE measures payoff dispersion divided by √m. It cannot estimate integration error. At 1,000 paths, repeating the grid 200 times would give the same interval and 200 hits, so it cannot establish 95% coverage. A 12-month grid with ten values per month needs **10¹² points**. Low-discrepancy quasi-Monte Carlo sequences avoid enumerating every combination.

## Runtime

Median milliseconds over three repeats after one warm-up per size and pricer. Both versions used identical seed-42 draws. Each run timed list generation, estimation on that list and their total. Each column has its own median.

| Paths | Sums: generate / estimate / total | Welford: generate / estimate / total |
|---:|---:|---:|
| 1,000 | 0.125 / 0.144 / **0.268** | 0.128 / 0.165 / **0.289** |
| 10,000 | 1.272 / 1.500 / **2.745** | 1.224 / 1.806 / **3.030** |
| 100,000 | 14.951 / 16.616 / **31.009** | 14.207 / 25.087 / **38.354** |
| 1,000,000 | 154.391 / 182.026 / **336.417** | 164.915 / 208.963 / **364.179** |

A 1,000× increase in paths took about 1,260× as long for both methods, consistent with approximately linear scaling. At 1M paths both estimated **9.914383**, with **SE 0.014402** and **√m × SE 14.4017**, close to the expected 14.4.

## Optional memory experiment

Run `python -B memory_experiment.py` to print the JSON measurements. At 1M paths and seed 42, the optimized running-sums pricer returned identical prices and SEs for streamed and stored draws. Each configuration ran once in a fresh process, with tracing active before generation and a 60-second timeout.

| Input | Peak traced bytes | Peak MiB | Traced runtime |
|---|---:|---:|---:|
| Streamed generator | 3,372 | 0.0032 | 1.172 s |
| Stored list | 32,449,672 | 30.9464 | 2.034 s |

Streaming saved **30.9432 MiB (99.9896%)**. It keeps only the current draw, generator state and accumulators, using O(1) auxiliary space. The list retains all draws, using O(m). These runtimes include tracing overhead; the runtime table above uses untraced measurements. [Saved memory results](memory_results.json)

## AI use and optimization decisions

I used AI to draft tests and code, check the worked example and interpret the measurements. I also used AI to estimate how long the optional memory test might take and decide whether to include it within the lab time budget. I included it with a 60-second limit per configuration.

- **Accepted for both optimized versions:** precompute a checked zero-payoff cutoff to skip unnecessary exponentials, and bind the random-number method once per generator. Both preserved the seeded draw sequence.
- **Accepted for running sums:** count every draw, skip additions for zero payoffs, and use a conditional positive payoff. Together with the cutoff and generator change, this gave the fastest 1M-path result, **225.81 ms**.
- **Rejected for Welford:** skipping zero observations would change the statistics. I also rejected the conditional replacement for `max()` in Welford: its measured 1M-path total rose from **271.32 to 278.39 ms**. I left multiprocessing out because the required workload already finished in under 0.4 seconds.

The required pricers remain the baselines. To reproduce the separate optimization comparison, run `python -B optimization/experiment.py optimization/repeat.csv` with a fresh output filename. [Optimization report and measured trade-offs](optimization/REPORT.md)
