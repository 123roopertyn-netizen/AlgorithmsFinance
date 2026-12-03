"""Build comparison.md and summary.json from the saved result files only (no measurement).

Usage: python3 -I compare.py <results_dir>
Reads:  same_harness_{welscher,garv,huize}.json, own_welscher_B.json, own_garv_B_raw.jsonl,
        own_huize_B_full_results.csv, own_huize_B_correctness.json, tests_{welscher,garv}.txt
Writes: comparison.md (tables), summary.json (machine-readable key results)
"""
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

R = Path(sys.argv[1])
ENG = ["welscher", "garv", "huize"]
NAME = {"welscher": "WelscherYannick", "garv": "SharmaGarv", "huize": "PengHuize"}
SCEN = ["buildup", "crowded", "mixed", "sweep", "cancel_churn"]
md = []
summary = {
    "schema": "peer_review_summary/1",
    "scope": "Version B (revised implementation) only; Version A not measured",
    "units": {"time": "seconds unless the key ends in _ms or _ns", "memory": "bytes (tracemalloc)"},
    "submissions": {
        "welscher": {"folder": "Submissions/WelscherYannick/Assignment1", "engine": "lob.book_b.BookB",
                     "entry_point": "process(event)"},
        "garv": {"folder": "Submissions/SharmaGarv/Assignment1", "engine": "orderbook.RevisedBook",
                 "entry_point": "process(event)"},
        "huize": {"folder": "Submissions/PengHuize/Assignment1", "engine": "lob.optimized.IndexedOrderBook via "
                  "lob.make_book('B')", "entry_point": "process_event(event)"},
    },
}


def load(name):
    p = R / name
    return json.loads(p.read_text()) if p.exists() else None


def ms(x):
    return f"{x * 1e3:.2f}" if isinstance(x, (int, float)) else (x or "–")


sh = {e: load(f"same_harness_{e}.json") for e in ENG}
summary["environment"] = {"python": sh["welscher"]["python"], "platform": sh["welscher"]["platform"]}

# ---------------- tests ----------------
tests = {}
for e in ("welscher", "garv"):
    t = (R / f"tests_{e}.txt").read_text() if (R / f"tests_{e}.txt").exists() else ""
    m = re.findall(r"Ran (\d+) tests?", t)
    tests[e] = {"tests_run": int(m[-1]) if m else None, "passed": bool(re.search(r"^OK", t, re.M))}
hc = load("own_huize_B_correctness.json") or {}
tests["huize"] = {"tests_run": hc.get("tests_run"), "passed": hc.get("passed")}
summary["own_test_suites"] = tests
md += ["## 0. Own test suites (unchanged)\n", "| submission | tests run | passed |", "|---|---|---|"]
md += [f"| {NAME[e]} | {tests[e]['tests_run']} | {tests[e]['passed']} |" for e in ENG]

# ---------------- E. correctness ----------------
rows = []
for i, r0 in enumerate(sh["welscher"]["crosscheck"]):
    rs = [sh[e]["crosscheck"][i] for e in ENG]
    rows.append({"scenario": r0["scenario"], "events": r0["events"], "seed": r0["seed"], "fills": r0["fills"],
                 "resting_orders_at_end": r0["resting_orders"],
                 "results_identical": len({r["results_sha256"] for r in rs}) == 1,
                 "final_book_identical": len({r["final_book_sha256"] for r in rs}) == 1,
                 "gross_tick_units_identical": len({r["gross_tick_units"] for r in rs}) == 1})
summary["equivalence"] = {"streams_checked": len(rows),
                          "all_results_identical": all(r["results_identical"] for r in rows),
                          "all_final_books_identical": all(r["final_book_identical"] for r in rows),
                          "per_stream": rows}
md += ["\n## 1. Equivalence of the three Version B engines (same harness)\n",
       "Per-event digest of (status, unfilled quantity, ordered fills: maker, taker, price, quantity) or "
       "(status, cancelled quantity), and digest of the final canonical book.\n",
       "| scenario | events | fills | resting at end | results identical | final book identical |",
       "|---|---|---|---|---|---|"]
md += [f"| {r['scenario']} | {r['events']:,} | {r['fills']:,} | {r['resting_orders_at_end']:,} | "
       f"{'yes' if r['results_identical'] else 'NO'} | {'yes' if r['final_book_identical'] else 'NO'} |" for r in rows]

# ---------------- A. replay ----------------
idx = {e: {(r["scenario"], r["events"], r["seed"]): r for r in sh[e]["replay"]} for e in ENG}
keys = [(r["scenario"], r["events"], r["seed"]) for r in sh["welscher"]["replay"]]
rep = []
md += ["\n## 2. Replay time, same harness (median of 5 repeats after 1 warmup, ms)\n",
       "| scenario | events | seed | WelscherYannick | SharmaGarv | PengHuize | Garv / Welscher | Huize / Welscher |",
       "|---|---|---|---|---|---|---|---|"]
for k in keys:
    v = {e: idx[e][k]["median_s"] for e in ENG}
    rep.append({"scenario": k[0], "events": k[1], "seed": k[2], "median_s": v,
                "events_per_s": {e: round(k[1] / v[e]) for e in ENG},
                "ratio_vs_welscher": {e: round(v[e] / v["welscher"], 3) for e in ("garv", "huize")}})
    md.append(f"| {k[0]} | {k[1]:,} | {k[2]} | {ms(v['welscher'])} | {ms(v['garv'])} | {ms(v['huize'])} | "
              f"{v['garv'] / v['welscher']:.2f}× | {v['huize'] / v['welscher']:.2f}× |")
geo = {}
for e in ("garv", "huize"):
    rs = [r["ratio_vs_welscher"][e] for r in rep]
    geo[e] = {"geometric_mean": round(math.exp(sum(map(math.log, rs)) / len(rs)), 2),
              "min": min(rs), "max": max(rs), "configurations": len(rs)}
fastest = {e: sum(min(r["median_s"], key=r["median_s"].get) == e for r in rep) for e in ENG}
summary["replay_same_harness"] = {"protocol": "1 warmup + 5 timed replays, fresh empty book each, median; "
                                              "parsing not timed; time.perf_counter; GC enabled",
                                  "slowdown_vs_welscher": geo, "fastest_count": fastest, "configs": rep}
md.append(f"\nGeometric mean over {len(rep)} configurations: SharmaGarv {geo['garv']['geometric_mean']}× "
          f"(range {geo['garv']['min']:.2f}–{geo['garv']['max']:.2f}), PengHuize {geo['huize']['geometric_mean']}× "
          f"(range {geo['huize']['min']:.2f}–{geo['huize']['max']:.2f}) the time of WelscherYannick. Fastest "
          f"engine per configuration: " + ", ".join(f"{NAME[e]} {fastest[e]}" for e in ENG) + ".")

# ---------------- B. latency ----------------
lat = []
md += ["\n## 3. Per-event latency, same harness (100,000 events, seed 42, ns, nearest rank)\n",
       "| scenario | p50 W | p50 G | p50 H | p95 W | p95 G | p95 H | p99 W | p99 G | p99 H |",
       "|---|---|---|---|---|---|---|---|---|---|"]
for i, s in enumerate(SCEN):
    r = {e: sh[e]["latency"][i] for e in ENG}
    lat.append({"scenario": s, "events": 100000, "seed": 42,
                **{f"p{p}_ns": {e: r[e][f"p{p}_ns"] for e in ENG} for p in (50, 95, 99)},
                "max_ns": {e: r[e]["max_ns"] for e in ENG}})
    md.append(f"| {s} | " + " | ".join(f"{r[e][f'p{p}_ns']:,}" for p in (50, 95, 99) for e in ENG) + " |")
summary["latency_same_harness"] = lat

# ---------------- C. memory ----------------
mem = []
md += ["\n## 4. Memory of the book after a replay, same harness (tracemalloc, 100,000 events, seed 42)\n",
       "tracemalloc starts after the input is loaded, so id strings and ints created by the JSON parser "
       "and kept by the book are not counted.\n",
       "| scenario | resting orders | bytes W | bytes G | bytes H | bytes/order W | bytes/order G | bytes/order H |",
       "|---|---|---|---|---|---|---|---|"]
for i, s in enumerate(SCEN):
    r = {e: sh[e]["memory"][i] for e in ENG}
    mem.append({"scenario": s, "events": 100000, "seed": 42, "resting_orders": r["welscher"]["resting_orders"],
                "book_bytes": {e: r[e]["book_bytes"] for e in ENG},
                "peak_bytes": {e: r[e]["peak_bytes"] for e in ENG},
                "bytes_per_order": {e: r[e]["bytes_per_order"] for e in ENG}})
    md.append(f"| {s} | {r['welscher']['resting_orders']:,} | " + " | ".join(f"{r[e]['book_bytes']:,}" for e in ENG)
              + " | " + " | ".join(str(r[e]["bytes_per_order"] or "–") for e in ENG) + " |")
summary["memory_same_harness"] = mem

# ---------------- D. large sell ----------------
sale = []
md += ["\n## 5. One large market sell, same harness (median of 5, fresh book each, construction not timed, ms)\n",
       "| book | sale (% of bid quantity) | fills | WelscherYannick | SharmaGarv | PengHuize |", "|---|---|---|---|---|---|"]
for i, r0 in enumerate(sh["welscher"]["sale"]):
    r = {e: sh[e]["sale"][i] for e in ENG}
    sale.append({"book": r0["book"], "fraction_pct": r0["fraction_pct"], "fills": {e: r[e]["fills"] for e in ENG},
                 "median_s": {e: r[e]["median_s"] for e in ENG}})
    md.append(f"| {r0['book']} | {r0['fraction_pct']}% | {r0['fills']:,} | "
              + " | ".join(ms(r[e]["median_s"]) for e in ENG) + " |")
summary["large_sell_same_harness"] = sale

# ---------------- F. own scripts ----------------
w = load("own_welscher_B.json")
g = [json.loads(x) for x in (R / "own_garv_B_raw.jsonl").read_text().splitlines()]
h = list(csv.DictReader(open(R / "own_huize_B_full_results.csv")))


def g_med(k):
    ok = [r["elapsed_seconds"] for r in g if r.get("phase") == "replay" and r["status"] == "ok"
          and (r["scenario"], r["event_count"], r["seed"]) == k]
    return statistics.median(ok) if len(ok) == 5 else None


def h_med(k):
    ok = [float(r["elapsed_seconds"]) for r in h if r["phase"] == "replay" and r["status"] == "completed"
          and (r["scenario"], int(r["event_count"]), int(r["seed"])) == k]
    return statistics.median(ok) if len(ok) == 5 else None


own = []
md += ["\n## 6. Each submission's own benchmark code, Version B only (replay median of 5, ms)\n",
       "Different harnesses: WelscherYannick fresh process per configuration; SharmaGarv fresh worker process, "
       "deadline check every 256 events; PengHuize one process for all configurations, deadline check every "
       "1,000 events. – = not part of that submission's protocol or not completed.\n",
       "| scenario | events | seed | WelscherYannick | SharmaGarv | PengHuize |", "|---|---|---|---|---|---|"]
wt = {(r["scenario"], r["events"], r["seed"]): r["median_s"] for r in w["timing"]}
for k in sorted(set(wt) | {(r["scenario"], r["event_count"], r["seed"]) for r in g if r.get("phase") == "replay"},
                key=lambda k: (k[1], k[2], SCEN.index(k[0]))):
    v = {"welscher": wt.get(k), "garv": g_med(k), "huize": h_med(k)}
    own.append({"scenario": k[0], "events": k[1], "seed": k[2], "median_s": v})
    if k[2] == 42:
        md.append(f"| {k[0]} | {k[1]:,} | {k[2]} | " + " | ".join(ms(v[e]) for e in ENG) + " |")
agree = []
for o in own:
    s = idx["welscher"].get((o["scenario"], o["events"], o["seed"]))
    if s:
        for e in ENG:
            if o["median_s"][e] and (o["scenario"], o["events"], o["seed"]) in idx[e]:
                agree.append(o["median_s"][e] / idx[e][(o["scenario"], o["events"], o["seed"])]["median_s"])
stops = [{"scenario": r.get("scenario"), "events": r.get("event_count"), "phase": r.get("phase"),
          "status": r.get("status"), "reason": r.get("reason")} for r in g if r.get("status") in ("stopped", "error")]
summary["own_benchmark_code_B_only"] = {
    "replay_median_s": own,
    "own_vs_same_harness_ratio": {"min": round(min(agree), 3), "max": round(max(agree), 3), "n": len(agree)},
    "garv_stopped_or_error_records": stops}
md.append(f"\nOwn-code medians divided by same-harness medians for the same configuration: "
          f"{min(agree):.2f}–{max(agree):.2f} (n = {len(agree)}). SharmaGarv stopped/error records: "
          + ("; ".join(f"{s['scenario']} {s['events']} {s['phase']} {s['status']}" for s in stops) or "none") + ".")

(R / "comparison.md").write_text("# Peer review: generated tables\n\nGenerated by `scripts/compare.py` from the "
                                 "files in this folder. Explanations: `../README.md`.\n\n" + "\n".join(md) + "\n")
(R / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
print("wrote", R / "comparison.md", R / "summary.json")
