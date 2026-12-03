"""Run matched Version B 100k peer benchmarks with explicit censoring."""

from __future__ import annotations

import csv
import gc
import gzip
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ASSIGNMENT_ROOT = Path(__file__).resolve().parent
REPOSITORY_ROOT = ASSIGNMENT_ROOT.parents[2]
RESULTS_ROOT = ASSIGNMENT_ROOT / "peer_review_results"
DATA_ROOT = ASSIGNMENT_ROOT / "peer_review_data" / "version_a_100k_seed42"
GENERATOR = ASSIGNMENT_ROOT / "02_data" / "supplied" / "generate_orders.py"
SCENARIOS = ("buildup", "cancel_churn", "crowded", "mixed", "sweep")
SUBMISSIONS = ("ErtenZeynep", "SinghJoga", "LaviBen")
EVENT_COUNT = 100_000
SEED = 42
LEVELS = 1_000
REPEATS = 5
WARMUP_EVENTS = 1_000
ENGINE_TIMEOUT_SECONDS = 120.0


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stable_digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
    ).hexdigest()


def event_count(path: Path) -> int:
    count = 0
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line in source:
            if line.strip():
                count += 1
    return count


def load_events(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"event at line {line_number} is not an object")
            rows.append(row)
    if len(rows) != EVENT_COUNT:
        raise ValueError(f"expected {EVENT_COUNT} events, observed {len(rows)}")
    return rows


def prepare_workloads() -> dict[str, Any]:
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    generated = []
    for scenario in SCENARIOS:
        path = DATA_ROOT / f"{scenario}_100000_seed42.jsonl.gz"
        if not path.exists():
            command = [
                sys.executable,
                str(GENERATOR),
                "--scenario",
                scenario,
                "--events",
                str(EVENT_COUNT),
                "--levels",
                str(LEVELS),
                "--seed",
                str(SEED),
                "--out",
                str(path),
            ]
            completed = subprocess.run(
                command,
                cwd=REPOSITORY_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            if completed.returncode != 0:
                raise RuntimeError(
                    f"generator failed for {scenario}: {completed.stderr.strip()}"
                )
        observed = event_count(path)
        if observed != EVENT_COUNT:
            raise ValueError(f"{path} contains {observed} events")
        generated.append(
            {
                "scenario": scenario,
                "event_count": observed,
                "seed": SEED,
                "levels": LEVELS,
                "path": path.relative_to(REPOSITORY_ROOT).as_posix(),
                "sha256": sha256_file(path),
            }
        )
    manifest = {
        "generator_path": GENERATOR.relative_to(REPOSITORY_ROOT).as_posix(),
        "generator_sha256": sha256_file(GENERATOR),
        "workloads": generated,
    }
    (DATA_ROOT / "review_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def submission_details(
    submission: str,
) -> tuple[Path, type[Any], str, Callable[[Any], Any]]:
    project = REPOSITORY_ROOT / "Submissions" / submission / "Assignment1"
    if submission == "ErtenZeynep":
        sys.path.insert(0, str(project / "04_implementation"))
        from orderbook.optimized import OptimizedOrderBook

        return project, OptimizedOrderBook, "process_event", lambda book: book.canonical_snapshot()
    if submission == "SinghJoga":
        sys.path.insert(0, str(project))
        from orderbook.revised import OrderBook

        return project, OrderBook, "process_event", lambda book: book.inspect_book()
    if submission == "LaviBen":
        sys.path.insert(0, str(project))
        from orderbook.revised import RevisedOrderBook

        return project, RevisedOrderBook, "ProcessEvent", lambda book: book.InspectBook()
    raise ValueError(f"unknown submission: {submission}")


def normalized_snapshot(snapshot: Any) -> list[dict[str, Any]]:
    if isinstance(snapshot, dict) and set(snapshot) >= {"bids", "asks"}:
        orders = list(snapshot["bids"]) + list(snapshot["asks"])
    elif isinstance(snapshot, list):
        orders = snapshot
    else:
        raise TypeError("unsupported snapshot format")
    normalized = [
        {
            "order_id": order["order_id"],
            "side": order["side"],
            "price_ticks": order["price_ticks"],
            "qty_units": order["qty_units"],
            "seq": order.get("arrival_seq", order.get("seq")),
        }
        for order in orders
    ]
    return sorted(
        normalized,
        key=lambda order: (
            0 if order["side"] == "BUY" else 1,
            -order["price_ticks"]
            if order["side"] == "BUY"
            else order["price_ticks"],
            order["seq"],
        ),
    )


def base_record(submission: str, scenario: str, repetition: int) -> dict[str, Any]:
    project = REPOSITORY_ROOT / "Submissions" / submission / "Assignment1"
    implementation = project / (
        "04_implementation/orderbook/optimized.py"
        if submission == "ErtenZeynep"
        else "orderbook/revised.py"
    )
    workload = DATA_ROOT / f"{scenario}_100000_seed42.jsonl.gz"
    return {
        "submission": submission,
        "version": "B",
        "engine": "optimized" if submission == "ErtenZeynep" else "revised",
        "event_count": EVENT_COUNT,
        "scenario": scenario,
        "seed": SEED,
        "repetition": repetition,
        "workload_path": workload.relative_to(REPOSITORY_ROOT).as_posix(),
        "workload_sha256": sha256_file(workload),
        "implementation_path": implementation.relative_to(REPOSITORY_ROOT).as_posix(),
        "implementation_sha256": sha256_file(implementation),
        "warmup_event_count": WARMUP_EVENTS,
        "engine_timeout_seconds": ENGINE_TIMEOUT_SECONDS,
        "timed_region": "fresh book process-event loop only",
        "python_hash_seed": os.environ.get("PYTHONHASHSEED"),
    }


def worker(submission: str, scenario: str, repetition: int) -> int:
    project, book_class, method_name, inspect = submission_details(submission)
    del project
    workload = DATA_ROOT / f"{scenario}_100000_seed42.jsonl.gz"
    events = load_events(workload)

    disposable = book_class()
    warm_method = getattr(disposable, method_name)
    for event in events[:WARMUP_EVENTS]:
        warm_method(event)
    del warm_method
    del disposable
    gc.collect()

    book = book_class()
    if book.last_accepted_seq is not None or normalized_snapshot(inspect(book)):
        raise AssertionError("measured book is not fresh and empty")
    record = base_record(submission, scenario, repetition)

    process_event = getattr(book, method_name)
    print("__READY__", flush=True)
    if sys.stdin.readline().strip() != "GO":
        raise RuntimeError("worker did not receive controller start signal")
    started = time.perf_counter()
    for event in events:
        process_event(event)
    engine_seconds = time.perf_counter() - started

    snapshot = normalized_snapshot(inspect(book))
    completed_record = {
        **record,
        "status": "completed",
        "engine_seconds": engine_seconds,
        "events_per_second": len(events) / engine_seconds,
        "last_accepted_seq": book.last_accepted_seq,
        "final_active_orders": len(snapshot),
        "final_snapshot_digest": stable_digest(snapshot),
    }
    print(json.dumps(completed_record, sort_keys=True, separators=(",", ":")))
    return 0


def run_worker(submission: str, scenario: str, repetition: int) -> dict[str, Any]:
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        submission,
        scenario,
        str(repetition),
    ]
    worker_environment = os.environ.copy()
    worker_environment["PYTHONHASHSEED"] = "0"
    process = subprocess.Popen(
        command,
        cwd=REPOSITORY_ROOT,
        env=worker_environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if process.stdin is None or process.stdout is None:
        process.kill()
        process.wait()
        raise RuntimeError("worker communication pipes are unavailable")
    ready = process.stdout.readline().strip()
    if ready != "__READY__":
        stderr = process.stderr.read().strip() if process.stderr is not None else ""
        process.kill()
        process.wait()
        raise RuntimeError(
            f"worker did not become ready for {submission}/{scenario}/r{repetition}; "
            f"stdout={ready!r}; stderr={stderr}"
        )
    process.stdin.write("GO\n")
    process.stdin.flush()
    try:
        stdout, stderr = process.communicate(timeout=ENGINE_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        return {
            **base_record(submission, scenario, repetition),
            "status": "timeout",
            "engine_seconds": None,
            "events_per_second": None,
            "last_accepted_seq": None,
            "final_active_orders": None,
            "final_snapshot_digest": None,
        }
    lines = [line for line in stdout.splitlines() if line.strip()]
    if len(lines) == 1 and process.returncode == 0:
        record = json.loads(lines[0])
        if record.get("status") == "completed":
            return record
    raise RuntimeError(
        f"worker failed for {submission}/{scenario}/r{repetition}; "
        f"returncode={process.returncode}; stderr={stderr.strip()}"
    )


def skipped_record(submission: str, scenario: str, repetition: int) -> dict[str, Any]:
    return {
        **base_record(submission, scenario, repetition),
        "status": "skipped_after_timeout",
        "engine_seconds": None,
        "events_per_second": None,
        "last_accepted_seq": None,
        "final_active_orders": None,
        "final_snapshot_digest": None,
    }


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    scenario_rows = []
    for submission in SUBMISSIONS:
        for scenario in SCENARIOS:
            selected = [
                row
                for row in records
                if row["submission"] == submission and row["scenario"] == scenario
            ]
            completed = [
                row["engine_seconds"]
                for row in selected
                if row["status"] == "completed"
            ]
            status = "complete" if len(completed) == REPEATS else "right_censored"
            scenario_rows.append(
                {
                    "submission": submission,
                    "version": "B",
                    "event_count": EVENT_COUNT,
                    "scenario": scenario,
                    "status": status,
                    "completed_repeats": len(completed),
                    "timeout_repeats": sum(
                        row["status"] == "timeout" for row in selected
                    ),
                    "skipped_repeats": sum(
                        row["status"] == "skipped_after_timeout" for row in selected
                    ),
                    "median_seconds": (
                        statistics.median(completed)
                        if len(completed) == REPEATS
                        else None
                    ),
                }
            )

    comparisons = []
    for scenario in SCENARIOS:
        scenario_values = {
            row["submission"]: row["median_seconds"]
            for row in scenario_rows
            if row["scenario"] == scenario
        }
        erten = scenario_values["ErtenZeynep"]
        for peer in ("SinghJoga", "LaviBen"):
            peer_value = scenario_values[peer]
            comparisons.append(
                {
                    "scenario": scenario,
                    "peer": peer,
                    "peer_median_seconds": peer_value,
                    "erten_median_seconds": erten,
                    "peer_over_erten_runtime_ratio": (
                        peer_value / erten
                        if peer_value is not None and erten is not None
                        else None
                    ),
                }
            )
    return {"scenario_summary": scenario_rows, "comparisons": comparisons}


def environment_record() -> dict[str, Any]:
    return {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "logical_cpu_count": os.cpu_count(),
        "protocol": {
            "version": "peer-review-version-b-100k-v1",
            "event_count": EVENT_COUNT,
            "scenarios": list(SCENARIOS),
            "seed": SEED,
            "levels": LEVELS,
            "repeats": REPEATS,
            "warmup_events": WARMUP_EVENTS,
            "engine_timeout_seconds": ENGINE_TIMEOUT_SECONDS,
            "remaining_repeats_after_first_timeout": "skipped_after_timeout",
            "fresh_process_per_measurement": True,
            "fresh_book_per_measurement": True,
            "input_read_and_parse_excluded": True,
            "round_robin_submission_order": True,
        },
    }


def controller() -> int:
    manifest = prepare_workloads()
    run_id = datetime.now(timezone.utc).strftime("version_b_100k_%Y%m%dT%H%M%SZ")
    output_dir = RESULTS_ROOT / run_id
    output_dir.mkdir(parents=True, exist_ok=False)
    raw_path = output_dir / "raw_results.jsonl"
    records: list[dict[str, Any]] = []
    censored: set[tuple[str, str]] = set()
    plan_index = 0

    with raw_path.open("x", encoding="utf-8", newline="\n") as raw_output:
        for repetition in range(1, REPEATS + 1):
            for scenario_index, scenario in enumerate(SCENARIOS):
                offset = (repetition - 1 + scenario_index) % len(SUBMISSIONS)
                order = SUBMISSIONS[offset:] + SUBMISSIONS[:offset]
                for submission in order:
                    plan_index += 1
                    key = (submission, scenario)
                    print(
                        f"[{plan_index}/{REPEATS * len(SCENARIOS) * len(SUBMISSIONS)}] "
                        f"{submission} Version B {scenario} 100k repetition {repetition}",
                        flush=True,
                    )
                    if key in censored:
                        record = skipped_record(submission, scenario, repetition)
                    else:
                        record = run_worker(submission, scenario, repetition)
                        if record["status"] == "timeout":
                            censored.add(key)
                    records.append(record)
                    raw_output.write(
                        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
                    )
                    raw_output.flush()
                    os.fsync(raw_output.fileno())
                    print(f"status={record['status']}", flush=True)

    summary = summarize(records)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_dir / "environment.json").write_text(
        json.dumps(environment_record(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (output_dir / "workload_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with (output_dir / "scenario_summary.csv").open(
        "x", encoding="utf-8", newline=""
    ) as target:
        writer = csv.DictWriter(
            target, fieldnames=list(summary["scenario_summary"][0])
        )
        writer.writeheader()
        writer.writerows(summary["scenario_summary"])
    print(f"results={output_dir}")
    print(json.dumps(summary, indent=2))
    return 0


def main() -> int:
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        return worker(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    if len(sys.argv) != 1:
        raise SystemExit("usage: peer_review_benchmark_100k.py")
    return controller()


if __name__ == "__main__":
    raise SystemExit(main())
