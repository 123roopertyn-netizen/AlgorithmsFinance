#!/usr/bin/env python3
"""Independently audit saved measurements; optionally inspect in local Chrome."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    data = json.loads((RESULTS / "summary.json").read_text())
    env = data["environment"]
    groups = [json.loads(line) for line in (RESULTS / "raw_trials.jsonl").read_text().splitlines()]
    expected = {(s, v, n, w, seed) for s in ("HardiKhushi", "LiuHaina", "WelscherYannick")
                for v in ("baseline", "revised") for n in env["sizes"]
                for w in env["scenarios"] for seed in env["seeds"]}
    actual = [(g["student"], g["version"], g["events"], g["scenario"], g["seed"]) for g in groups]
    assert len(actual) == len(set(actual)) and set(actual) == expected
    all_samples = defaultdict(list)
    signatures = {}
    complete_trials = timeout_trials = 0
    for group in groups:
        assert group["input_unchanged"] is True
        key = (group["student"], group["version"], group["events"], group["scenario"])
        assert [t["repeat"] for t in group["trials"]] == list(range(len(group["trials"])))
        for i, trial in enumerate(group["trials"]):
            assert trial["phase"] == ("warmup" if i == 0 else "measured")
            if trial["status"] == "ok":
                assert 0 < trial["seconds"] < env["timeout_per_trial_seconds"]
                signature = (trial["final_book_sha256"], trial["last_result_sha256"])
                replay_key = (group["events"], group["scenario"], group["seed"])
                assert signatures.setdefault(replay_key, signature) == signature
                if i:
                    all_samples[key].append(trial["seconds"])
                complete_trials += 1
            else:
                assert trial["status"] == "timeout" and trial["seconds"] is None
                assert trial["repeat"] == group["trials"][-1]["repeat"]
                assert trial["limit_seconds"] == env["timeout_per_trial_seconds"]
                timeout_trials += 1
    medians = {}
    for summary in data["summary"]:
        key = (summary["student"], summary["version"], summary["events"], summary["scenario"])
        samples = sorted(all_samples[key])
        assert summary["samples"] == len(samples)
        if len(samples) == env["measured_repeats"] * len(env["seeds"]):
            middle = len(samples) // 2
            median = samples[middle] if len(samples) % 2 else (samples[middle-1] + samples[middle])/2
            assert summary["median_seconds"] == median
            assert summary["min_seconds"] == samples[0] and summary["max_seconds"] == samples[-1]
            medians[key] = median
        else:
            assert summary["status"] == "incomplete" and summary["median_seconds"] is None
    for ranking in data["rankings"]:
        values = [medians[(ranking["student"], ranking["version"], ranking["events"], scenario)]
                  for scenario in env["scenarios"]]
        assert abs(ranking["mean_workload_median_seconds"] - sum(values)/len(values)) < 1e-12
    for size in env["sizes"]:
        for version in ("baseline", "revised"):
            ranked = sorted((r for r in data["rankings"] if r["events"] == size and r["version"] == version),
                            key=lambda r: r["mean_workload_median_seconds"])
            assert [r["rank"] for r in ranked] == list(range(1, len(ranked)+1))
    total_events = 0
    inputs = json.loads((RESULTS / "inputs.json").read_text())
    for item in inputs:
        path = HERE / item["path"]
        assert sha(path) == item["sha256"]
        with gzip.open(path, "rt") as stream:
            count = sum(1 for _ in stream)
        assert count == item["events"]
        total_events += count
        assert all(g["input_sha256"] == item["sha256"] for g in groups
                   if (g["events"], g["scenario"], g["seed"]) == (item["events"], item["scenario"], item["seed"]))
    files = json.loads((RESULTS / "sources.json").read_text())
    for item in files:
        assert sha(HERE.parent.parent.parent / item["original"]) == item["sha256"]
        assert sha(HERE / "sources" / item["student"] / item["relative_path"]) == item["sha256"]
    assert sha(HERE / "benchmark_review.py") == env["benchmark_script_sha256"]
    html = (HERE / "dashboard.html").read_text()
    embedded = re.search(r'<script id="review-data" type="application/json">(.*?)</script>', html, re.S)
    assert embedded and json.loads(embedded[1]) == data
    return {"status": "passed", "configurations": len(groups), "summary_cases": len(data["summary"]),
            "successful_trials_including_warmups": complete_trials, "timeout_trials": timeout_trials,
            "input_files": len(inputs), "input_events": total_events, "unchanged_source_and_fixture_files": len(files),
            "dashboard_data_exactly_matches_saved_summary": True,
            "median_rank_and_final_state_checks": "passed",
            "checked_utc": datetime.now(timezone.utc).isoformat()}


def browser_check():
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if not chrome.exists():
        raise SystemExit("Local Chrome is unavailable; no browser verification claimed.")
    reports = []
    # Headless Chrome enforces a 500px minimum layout viewport on this machine.
    # Match the screenshot width to that viewport so the image is not clipped.
    for width, height, label in ((1440, 1100, "desktop"), (500, 844, "narrow")):
        command = [str(chrome), "--headless=new", "--disable-gpu", "--no-first-run",
                   "--no-default-browser-check", "--disable-background-networking",
                   "--disable-component-update", "--disable-sync", "--disable-extensions",
                   "--disable-crash-reporter", "--disable-breakpad", "--metrics-recording-only",
                   "--password-store=basic", "--use-mock-keychain", "--hide-scrollbars",
                   f"--user-data-dir={HERE / '.browser-profile'}",
                   f"--disk-cache-dir={HERE / '.browser-cache'}",
                   f"--window-size={width},{height}", "--virtual-time-budget=1500",
                   f"--screenshot={RESULTS / ('dashboard_' + label + '.png')}",
                   "--dump-dom", (HERE / "dashboard.html").as_uri() + "?qa=1"]
        result = subprocess.run(command, cwd=HERE, capture_output=True, text=True, timeout=60)
        (RESULTS / f"browser_{label}.log").write_text(result.stderr)
        (RESULTS / f"browser_{label}.html").write_text(result.stdout)
        match = re.search(r'<pre id="qa-result">(.*?)</pre>', result.stdout, re.S)
        assert result.returncode == 0 and match, f"Browser failed: {result.stderr[-2000:]}"
        report = json.loads(match[1])
        assert report["status"] == "passed", report
        assert report["filter_combinations"] == 36
        assert report["width"] == width, report
        report.update({"viewport": label, "dashboard_sha256": sha(HERE / "dashboard.html")})
        reports.append(report)
    return {"status": "passed", "runs": reports, "checked_utc": datetime.now(timezone.utc).isoformat()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true")
    args = parser.parse_args()
    result = browser_check() if args.browser else check()
    path = RESULTS / ("browser_qa.json" if args.browser else "review_audit.json")
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
