#!/usr/bin/env python3
"""Build the offline dashboard and CSV tables using saved measurements only."""
import csv
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build():
    env = json.loads((RESULTS / "environment.json").read_text())
    groups = [json.loads(line) for line in (RESULTS / "raw_trials.jsonl").read_text().splitlines()]
    raw = []
    cases = {}
    for group in groups:
        key = (group["student"], group["version"], group["events"], group["scenario"])
        cases.setdefault(key, []).append(group)
        for trial in group["trials"]:
            raw.append({"student": group["student"], "version": group["version"],
                        "assignment_version": "A" if group["version"] == "baseline" else "B",
                        "events": group["events"], "scenario": group["scenario"],
                        "seed": group["seed"], "repeat": trial["repeat"],
                        "phase": trial["phase"], "status": trial["status"],
                        "seconds": trial.get("seconds"),
                        "observed_wall_seconds": trial.get("observed_wall_seconds"),
                        "limit_seconds": trial.get("limit_seconds"),
                        "input_sha256": group["input_sha256"]})
    summary = []
    for (student, version, size, scenario), gs in sorted(cases.items()):
        samples = [t["seconds"] for g in gs for t in g["trials"]
                   if t["phase"] == "measured" and t["status"] == "ok"]
        complete = (len(gs) == len(env["seeds"]) and
                    len(samples) == env["measured_repeats"] * len(env["seeds"]))
        summary.append({"student": student, "version": version, "events": size,
                        "assignment_version": "A" if version == "baseline" else "B",
                        "scenario": scenario, "status": "complete" if complete else "incomplete",
                        "samples": len(samples), "expected_samples": env["measured_repeats"] * len(env["seeds"]),
                        "median_seconds": statistics.median(samples) if complete else None,
                        "min_seconds": min(samples) if samples else None,
                        "max_seconds": max(samples) if samples else None,
                        "timeout_trials": sum(t["status"] == "timeout" for g in gs for t in g["trials"])})
    rankings = []
    for size in env["sizes"]:
        for version in ("revised", "baseline"):
            scored = []
            for student in ("HardiKhushi", "LiuHaina", "WelscherYannick"):
                rows = [r for r in summary if r["student"] == student and r["version"] == version and r["events"] == size]
                if len(rows) == 5 and all(r["status"] == "complete" for r in rows):
                    scored.append({"student": student, "version": version, "events": size,
                                   "assignment_version": "A" if version == "baseline" else "B",
                                   "mean_workload_median_seconds": statistics.mean(r["median_seconds"] for r in rows),
                                   "total_five_workloads_seconds": sum(r["median_seconds"] for r in rows)})
            for rank, row in enumerate(sorted(scored, key=lambda x: x["mean_workload_median_seconds"]), 1):
                row["rank"] = rank
                rankings.append(row)
    write_csv(RESULTS / "raw_trials.csv", raw)
    write_csv(RESULTS / "summary.csv", summary)
    write_csv(RESULTS / "rankings.csv", rankings)
    payload = {"environment": env, "summary": summary, "rankings": rankings,
               "verification": json.loads((RESULTS / "verification.json").read_text())}
    (RESULTS / "summary.json").write_text(json.dumps(payload, indent=2) + "\n")
    template = (HERE / "dashboard.template.html").read_text()
    encoded = json.dumps(payload).replace("<", "\\u003c")
    (HERE / "dashboard.html").write_text(template.replace("__REVIEW_DATA__", encoded))
    lines = ["# Assignment 1 runtime review", "", "Fresh measurements of isolated, unchanged engine copies.", "",
             "10k/100k mean input events per complete replay, not that many whole-dataset repetitions.", "",
             "## Conclusions", ""]
    for size in env["sizes"]:
        for version in ("revised", "baseline"):
            ranked = sorted((r for r in rankings if r["events"] == size and r["version"] == version), key=lambda r: r["rank"])
            label = "Version B" if version == "revised" else "Version A"
            if ranked:
                winner = ranked[0]
                text = f"At {size:,} events, {label}'s fastest complete result is **{winner['student']}**, averaging **{winner['mean_workload_median_seconds'] * 1000:.3f} ms** across the five workloads."
                if len(ranked) > 1:
                    text += f" Second place, {ranked[1]['student']}, takes {ranked[1]['mean_workload_median_seconds'] / winner['mean_workload_median_seconds']:.2f} times as long."
                lines.extend([text, ""])
            else:
                lines.extend([f"At {size:,} events, {label} has no complete five-workload comparison, so an overall ranking would be unsupported. Per-workload completed times and stopped attempts remain available below.", ""])
    lines += ["Version B is not automatically fastest on every workload. The following cases have a lower measured Version A median; compare the sample ranges in the dashboard before interpreting small differences:", ""]
    for revised in (r for r in summary if r["version"] == "revised" and r["status"] == "complete"):
        baseline = next(r for r in summary if r["student"] == revised["student"] and r["version"] == "baseline" and r["events"] == revised["events"] and r["scenario"] == revised["scenario"])
        if baseline["status"] == "complete" and baseline["median_seconds"] < revised["median_seconds"]:
            lines.append(f"- {revised['student']}, {revised['events']:,} events, {revised['scenario']}: A {baseline['median_seconds'] * 1000:.3f} ms; B {revised['median_seconds'] * 1000:.3f} ms.")
    lines += ["", "## Version B (revised) rankings", "",
             "Each time is the equally weighted average of five workload medians. Each workload median pools five measured repeats for each of three seeds (15 samples). Lower is faster.", "",
             "| Events per replay | Rank | Student | Average time (ms) | Total for five replays (s) |",
             "|---|---|---|---|---|"]
    for row in sorted((r for r in rankings if r["version"] == "revised"), key=lambda r: (r["events"], r["rank"])):
        lines.append(f"| {row['events']:,} | {row['rank']} | {row['student']} | {row['mean_workload_median_seconds'] * 1000:.3f} | {row['total_five_workloads_seconds']:.6f} |")
    lines += ["", "## Version A (baseline) rankings", "",
              "Only complete five-workload comparisons receive an overall rank. Missing size/student combinations are incomplete and remain unranked.", "",
              "| Events per replay | Rank | Student | Average time (ms) | Total for five replays (s) |",
              "|---|---|---|---|---|"]
    for row in sorted((r for r in rankings if r["version"] == "baseline"), key=lambda r: (r["events"], r["rank"])):
        lines.append(f"| {row['events']:,} | {row['rank']} | {row['student']} | {row['mean_workload_median_seconds'] * 1000:.3f} | {row['total_five_workloads_seconds']:.6f} |")
    lines += ["", "## Per-workload results", "", "Times below are complete-replay medians in milliseconds. Incomplete cases have no assigned runtime or rank.", "",
              "| Student | Version | Events | Workload | Median (ms) | Samples | Timeout trials |",
              "|---|---|---|---|---|---|---|"]
    for row in summary:
        display = f"{row['median_seconds'] * 1000:.3f}" if row["status"] == "complete" else "Incomplete (trial limit)"
        version_name = "A (baseline)" if row["version"] == "baseline" else "B (revised)"
        lines.append(f"| {row['student']} | {version_name} | {row['events']:,} | {row['scenario']} | {display} | {row['samples']}/{row['expected_samples']} | {row['timeout_trials']} |")
    lines += ["", "## Interpretation and boundaries", "",
              "Version A is each student's original baseline; Version B is their revised implementation. Version B forms the primary comparison. Version A has separate rankings and can be compared with B using the dashboard's implementation filter. Incomplete baselines cannot be given a complete five-workload rank.", "",
              "One untimed full-stream warmup precedes five timed repeats on a fresh book. The processes run serially, with engine order shuffled within workloads. Inputs, Python interpreter, hash seed, workload sizes, and trial deadlines are shared. Garbage collection remains enabled; an explicit collection occurs before each trial, outside the timer.", "",
              f"Each trial has a {env['timeout_per_trial_seconds']:g}-second limit. A timed-out warmup or repeat stops that configuration; the remaining repeats are unattempted. A timeout is a censored observation, never zero or an invented completion time. Timeouts on warmups are identified in the raw table.", "",
              "Timing covers processing all preloaded event dictionaries through each engine's public dispatcher, including validation, matching, cancellations and result creation. It excludes process startup, imports, input generation, gzip/JSON parsing, empty-book creation, validation and final snapshots. It is not end-to-end file replay time or per-event latency.", "",
              "Five synthetic scenarios exercise different behavior; the average weights them equally. Results apply to this machine, interpreter and input generator. A synthetic workload win does not establish a universal ranking. These are elapsed wall times, so OS scheduling and other machine activity can affect small differences.", "",
              "The worked example has independently specified fills and final orders. An additional 90,000 small-stream event results agree across all six engines. Every completed benchmark trial has an agreeing final canonical book and last result; benchmark input dictionaries and original/copied source hashes are checked. This does not constitute a complete correctness proof.", "",
              "See `results/environment.json`, `sources.json`, `inputs.json`, `correctness.json`, `verification.json`, `raw_trials.jsonl` and the CSV exports for reproducible evidence.", "",
              f"Measured interpreter: {env['python'].splitlines()[0]}. OS: {env['os']}. Started: {env['started_utc']}.", ""]
    (HERE / "FINDINGS.md").write_text("\n".join(lines))
    text = ["ASSIGNMENT 1 RUNTIME RESULTS", "",
            "Version A = baseline. Version B = revised.",
            "Input sizes are events per complete order-book replay.",
            "Overall times: average of five workload medians, in milliseconds.",
            "Each complete workload median uses 15 measured replays (3 seeds x 5 repeats).", "",
            f"{'Student':<18} {'Version':<9} {'10,000 events (ms)':>20} {'100,000 events (ms)':>22}",
            "-" * 73]
    for student in ("HardiKhushi", "LiuHaina", "WelscherYannick"):
        for version in ("baseline", "revised"):
            values = []
            for size in (10000, 100000):
                ranked = next((r for r in rankings if r["student"] == student and r["version"] == version and r["events"] == size), None)
                values.append(f"{ranked['mean_workload_median_seconds'] * 1000:.3f}" if ranked else "Incomplete (10s limit)")
            label = "A" if version == "baseline" else "B"
            text.append(f"{student:<18} {label:<9} {values[0]:>20} {values[1]:>22}")
    text += ["", "RANKINGS (fastest first)"]
    for size in env["sizes"]:
        for version in ("baseline", "revised"):
            ranked = sorted((r for r in rankings if r["events"] == size and r["version"] == version), key=lambda r: r["rank"])
            label = "A" if version == "baseline" else "B"
            results = "; ".join(f"{r['rank']}. {r['student']} ({r['mean_workload_median_seconds'] * 1000:.3f} ms)" for r in ranked)
            text.append(f"{size:,} events, Version {label}: " + (results or "No complete five-workload result; unranked."))
    text += ["", "PER-WORKLOAD MEDIAN RUNTIMES (milliseconds)", "",
             f"{'Student':<18} {'Version':<9} {'Events':>8} {'Workload':<15} {'Runtime (ms)':>23}",
             "-" * 79]
    for row in summary:
        time_text = f"{row['median_seconds'] * 1000:.3f}" if row["status"] == "complete" else "Incomplete (10s limit)"
        text.append(f"{row['student']:<18} {row['assignment_version']:<9} {row['events']:>8,} {row['scenario']:<15} {time_text:>23}")
    text += ["", "Incomplete means a warmup or measured trial reached the 10-second limit.",
             "It is not a measured completion time. No overall rank is assigned if a workload is incomplete.", ""]
    (HERE / "Runtime Results.txt").write_text("\n".join(text))
    print(f"Built dashboard with {len(summary)} cases and {len(raw)} raw trial records.")


if __name__ == "__main__":
    build()
