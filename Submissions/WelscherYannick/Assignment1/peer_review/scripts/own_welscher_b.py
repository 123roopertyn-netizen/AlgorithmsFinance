"""Version B only, with WelscherYannick's own benchmark code (timing, latency, memory).

Calls the submission's unchanged functions from bench/ with version "B" instead of looping
over A and B: run_timing.run_config (fresh process, parse + warmup + 5 repeats, 120 s limit),
run_latency.measure (per-event perf_counter_ns) and the run_memory.py worker (tracemalloc).
Usage: python3 own_welscher_b.py <project_copy> <out.json>
"""
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2])
sys.path.insert(0, str(ROOT / "bench"))
import _util  # noqa: E402  (also puts ROOT on sys.path)
import run_latency  # noqa: E402
import run_timing  # noqa: E402
from lob.common import read_events  # noqa: E402

out = {"timing": [], "latency": [], "memory": []}

# 1. Replay timing: fresh process per configuration, parse + warmup + 5 repeats (run_timing.run_config)
configs = [(s, n, seed) for n in _util.SIZES for s in _util.SCENARIOS for seed in _util.SEEDS] + _util.MILLION
for s, n, seed in configs:
    status, recs, err = run_timing.run_config("B", _util.input_path(s, n, seed))
    reps = [r["elapsed_s"] for r in recs if r["phase"] == "replay" and r["repeat"] >= 1]
    parse = next((r["elapsed_s"] for r in recs if r["phase"] == "parse"), None)
    med = statistics.median(reps) if len(reps) == _util.REPEATS else None
    out["timing"].append({"scenario": s, "events": n, "seed": seed, "status": status, "err": err,
                          "parse_s": parse, "repeats_s": reps, "median_s": med})
    print(f"timing B {s:12s} {n:>8d} s{seed}: {status} median {med}", flush=True)

# 2. Per-event latency (run_latency.measure, warmup on a prefix as in run_latency.main)
for s, n, seed in run_latency.CONFIGS:
    events = read_events(_util.input_path(s, n, seed))
    kinds = [ev["type"] for ev in events]
    run_latency.measure("B", events[: min(2000, n)])
    lat = run_latency.measure("B", events)
    tenth = max(1, n // 10)
    out["latency"].append({"scenario": s, "events": n, "seed": seed,
                           "all": run_latency.summarize(lat),
                           "early_first_10pct": run_latency.summarize(lat[:tenth]),
                           "late_last_10pct": run_latency.summarize(lat[-tenth:]),
                           "by_type": {k: run_latency.summarize([v for v, t in zip(lat, kinds) if t == k])
                                       for k in sorted(set(kinds))}})
    print(f"latency B {s:12s} {n:>8d} s{seed}: p50 {out['latency'][-1]['all']['p50_ns']} ns", flush=True)

# 3. Memory: the project's own memory worker, fresh process, version B
for s, n, seed in [(s, n, seed) for n in (10000, 100000) for s in _util.SCENARIOS for seed in (42, 43, 44)]:
    cmd = [sys.executable, str(ROOT / "bench" / "run_memory.py"), "--worker", "B", s, str(n), str(seed)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=480, cwd=ROOT)
    lines = [json.loads(x) for x in proc.stdout.splitlines() if x.strip()]
    rec = {"scenario": s, "events": n, "seed": seed, "returncode": proc.returncode}
    for r in lines:
        if r["phase"] in ("replay_peak", "book_after", "book_after_incl_input_objects", "input"):
            rec[r["phase"]] = r
    out["memory"].append(rec)
    print(f"memory B {s:12s} {n:>8d} s{seed}: rc {proc.returncode}", flush=True)

OUT.write_text(json.dumps(out, indent=1))
print("wrote", OUT)
