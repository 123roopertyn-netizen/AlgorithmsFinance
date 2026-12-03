"""Same-harness comparison: one submission's unchanged Version B engine on the shared inputs.

Called by run_peer_review.sh once per engine, each in its own fresh process, one after
another (never in parallel). Every engine gets the identical parsed events, the same plain
replay loop, the same timer and the same protocol. Engines are only imported and called
through their public event entry point; no engine code is modified.

  welscher -> lob.book_b.BookB().process(event),       inspect_book()
  garv     -> orderbook.RevisedBook().process(event),   inspect()
  huize    -> lob.make_book("B").process_event(event),  inspect_book()

Sections (output keys): replay, latency, memory, sale, crosscheck. See ../README.md.
Usage: python3 -I neutral_b.py <welscher|garv|huize> <project_copy> <data_dir> <out.json>
"""
import gc
import gzip
import hashlib
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

ENGINE, ROOT, DATA, OUT = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]), Path(sys.argv[4])
sys.path.insert(0, str(ROOT))
if ENGINE == "welscher":
    from lob.book_b import BookB as make
    PROC, INSPECT = "process", "inspect_book"
elif ENGINE == "garv":
    from orderbook import RevisedBook as make
    PROC, INSPECT = "process", "inspect"
elif ENGINE == "huize":
    from lob import make_book

    def make():
        return make_book("B")
    PROC, INSPECT = "process_event", "inspect_book"
else:
    raise SystemExit("unknown engine")

REPEATS = 5


def path(s, n, seed, levels=1000):
    return DATA / f"{s}_{n}_s{seed}_l{levels}.jsonl.gz"


def load(p):  # identical parser for every engine, never timed
    with gzip.open(p, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def replay(events):
    book = make()
    proc = getattr(book, PROC)
    t = time.perf_counter()
    for ev in events:
        proc(ev)
    return time.perf_counter() - t, book


def pct(sorted_vals, p):  # nearest rank
    k = max(1, -(-p * len(sorted_vals) // 100))
    return sorted_vals[k - 1]


out = {"engine": ENGINE, "python": sys.version.split()[0], "platform": platform.platform(),
       "replay": [], "latency": [], "memory": [], "sale": [], "crosscheck": []}
SCEN = ("buildup", "crowded", "mixed", "sweep", "cancel_churn")

# 1. Replay: warmup + 5 timed repeats on a fresh empty book each, median
configs = ([(s, n, 42) for n in (1000, 10000, 100000) for s in SCEN]
           + [(s, 100000, seed) for s in SCEN for seed in (43, 44)]
           + [("buildup", 1000000, 42), ("mixed", 1000000, 42)])
for s, n, seed in configs:
    events = load(path(s, n, seed))
    times = []
    for rep in range(REPEATS + 1):
        gc.collect()
        el, book = replay(events)
        del book
        if rep:
            times.append(el)
    med = statistics.median(times)
    out["replay"].append({"scenario": s, "events": n, "seed": seed, "repeats_s": times, "median_s": med,
                          "events_per_s": n / med})
    print(f"replay {ENGINE} {s:12s} {n:>8d} s{seed}: {med * 1e3:9.2f} ms", flush=True)
    del events

OUT.write_text(json.dumps(out, indent=1))  # partial save
# 2. Per-event latency, 100,000 events seed 42 (warmup on a 2,000-event prefix, fresh book)
for s in SCEN:
    events = load(path(s, 100000, 42))
    replay(events[:2000])
    book = make()
    proc = getattr(book, PROC)
    pc = time.perf_counter_ns
    lat = [0] * len(events)
    gc.collect()
    for i, ev in enumerate(events):
        t = pc()
        proc(ev)
        lat[i] = pc() - t
    srt = sorted(lat)
    by_type = {}
    for k in sorted({ev["type"] for ev in events}):
        v = sorted(x for x, ev in zip(lat, events) if ev["type"] == k)
        by_type[k] = {"p50_ns": pct(v, 50), "p99_ns": pct(v, 99)}
    out["latency"].append({"scenario": s, "events": 100000, "seed": 42, "p50_ns": pct(srt, 50),
                           "p95_ns": pct(srt, 95), "p99_ns": pct(srt, 99), "max_ns": srt[-1],
                           "by_type": by_type})
    print(f"latency {ENGINE} {s:12s}: p50 {pct(srt, 50)} ns p99 {pct(srt, 99)} ns", flush=True)

OUT.write_text(json.dumps(out, indent=1))  # partial save
# 3. Memory: tracemalloc started after loading the input; book held after the replay
for s in SCEN:
    events = load(path(s, 100000, 42))
    gc.collect()
    tracemalloc.start()
    book = make()
    proc = getattr(book, PROC)
    for ev in events:
        proc(ev)
    gc.collect()
    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    resting = len(getattr(book, INSPECT)())
    out["memory"].append({"scenario": s, "events": 100000, "seed": 42, "book_bytes": cur, "peak_bytes": peak,
                          "resting_orders": resting,
                          "bytes_per_order": round(cur / resting, 1) if resting else None})
    print(f"memory {ENGINE} {s:12s}: book {cur} B, peak {peak} B, {resting} orders", flush=True)
    del book, events

OUT.write_text(json.dumps(out, indent=1))  # partial save
# 4. One large market sell on the same book (buildup 100,000 events, seed 42; 1,000 and 4 prices)
for levels in (1000, 4):
    events = load(path("buildup", 100000, 42, levels))
    for frac in (10, 100):
        times, fills = [], None
        for rep in range(REPEATS + 1):
            gc.collect()
            _, book = replay(events)  # construction, not timed here
            orders = getattr(book, INSPECT)()
            bid_qty = sum(o["qty_units"] for o in orders if o["side"] == "BUY")
            sell = {"seq": events[-1]["seq"] + 1, "event_id": "big-sell", "type": "MARKET_SELL",
                    "order_id": "big-sell", "qty_units": -(-bid_qty * frac // 100)}
            proc = getattr(book, PROC)
            t = time.perf_counter()
            res = proc(sell)
            el = time.perf_counter() - t
            fills = len(res["fills"])
            if rep:
                times.append(el)
            del book
        out["sale"].append({"book": f"buildup 100000 s42 l{levels}", "fraction_pct": frac, "fills": fills,
                            "repeats_s": times, "median_s": statistics.median(times)})
        print(f"sale {ENGINE} l{levels} {frac}%: {statistics.median(times) * 1e3:.2f} ms, {fills} fills", flush=True)
    del events


OUT.write_text(json.dumps(out, indent=1))  # partial save
# 5. Cross-check: digest of every event's result and of the final book (compared across engines)
def norm(r):
    if "fills" in r:
        return [r["status"], r["unfilled_qty_units"],
                [[f["maker_id"], f["taker_id"], f["price_ticks"], f["qty_units"]] for f in r["fills"]]]
    return [r["status"], r.get("cancelled_qty_units")]


for s, n in [(s, n) for n in (10000, 100000) for s in SCEN] + [("mixed", 1000000)]:
    events = load(path(s, n, 42))
    book = make()
    proc = getattr(book, PROC)
    h = hashlib.sha256()
    nfills = proceeds = 0
    for ev in events:
        r = proc(ev)
        h.update(json.dumps(norm(r)).encode())
        for f in r.get("fills", ()):
            nfills += 1
            proceeds += f["price_ticks"] * f["qty_units"]
    final = [[o["order_id"], o["side"], o["price_ticks"], o["qty_units"], o["arrival_seq"]]
             for o in getattr(book, INSPECT)()]
    out["crosscheck"].append({"scenario": s, "events": n, "seed": 42, "results_sha256": h.hexdigest(),
                              "final_book_sha256": hashlib.sha256(json.dumps(final).encode()).hexdigest(),
                              "fills": nfills, "gross_tick_units": proceeds, "resting_orders": len(final)})
    print(f"crosscheck {ENGINE} {s:12s} {n:>8d}: {h.hexdigest()[:12]} fills {nfills}", flush=True)
    del book, events

OUT.write_text(json.dumps(out, indent=1))
print("wrote", OUT)
