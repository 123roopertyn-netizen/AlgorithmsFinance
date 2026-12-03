"""Version B only, with SharmaGarv's own benchmark code.

Uses his unchanged benchmark.launch() and stream worker (parse x5, 500-event warmup,
replay x5, latency run, tracemalloc run) with '--version B' only, his 3 s phase budget and
his 90 s / 45 s worker watchdogs, in his grid order (scenario, seed, size, then the
1,000,000-event buildup attempt), followed by his summarize(). His liquidation workers and
diagnostics() are not run (they cover both versions). Inputs are the shared generator files
(same generate_orders.py, SHA-256 ef7f3154...). Writes results/raw.jsonl and
results/summary.json inside the given copy, as his parent() would.
Usage: python3 -B own_garv_b.py <project_copy> <data_dir>
"""
import os
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
DATA = Path(sys.argv[2]).resolve()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
import benchmark as gb  # noqa: E402

gb.RESULTS.mkdir(exist_ok=True)
if (gb.RESULTS / "raw.jsonl").exists():
    raise SystemExit("results/raw.jsonl exists; use a fresh copy")

for scenario in gb.SCENARIOS:
    for seed in [42, 43, 44]:
        for size in [1000, 10000, 100000]:
            path = DATA / f"{scenario}_{size}_s{seed}_l1000.jsonl.gz"
            print(f"B {scenario} seed={seed} M={size}", flush=True)
            gb.launch(["--worker", "stream", "--version", "B", "--scenario", scenario, "--seed", str(seed),
                       "--size", str(size), "--path", str(path), "--limit", "3"], 90,
                      dict(version="B", scenario=scenario, seed=seed, event_count=size))
path = DATA / "buildup_1000000_s42_l1000.jsonl.gz"
print("B million-event attempt", flush=True)
gb.launch(["--worker", "stream", "--version", "B", "--scenario", "buildup", "--seed", "42",
           "--size", "1000000", "--path", str(path), "--limit", "3"], 45,
          dict(version="B", scenario="buildup", seed=42, event_count=1000000))
gb.summarize()
print("done", flush=True)
