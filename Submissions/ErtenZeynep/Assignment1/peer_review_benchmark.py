"""Run matched, reviewer-owned benchmarks without modifying peer submissions."""

from __future__ import annotations

import argparse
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
SCENARIOS = ("buildup", "cancel_churn", "crowded", "mixed", "sweep")
SUBMISSIONS = ("ErtenZeynep", "SinghJoga", "LaviBen")
REPEATS = 5
EXPECTED_EVENTS = 10_000
WARMUP_EVENTS = 1_000
ENGINE_VERSION = "A"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stable_digest(value: Any) -> str:
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def load_events(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError(f"event at line {line_number} is not an object")
            events.append(event)
    if len(events) != EXPECTED_EVENTS:
        raise ValueError(
            f"expected {EXPECTED_EVENTS} events in {path}, observed {len(events)}"
        )
    return events


def submission_details(
    submission: str,
) -> tuple[Path, Path, type[Any], str, Callable[[Any], Any]]:
    if submission == "ErtenZeynep":
        project = REPOSITORY_ROOT / "Submissions" / submission / "Assignment1"
        import_root = project / "04_implementation"
        data_dir = project / "02_data" / "supplied" / "data"
        sys.path.insert(0, str(import_root))
        if ENGINE_VERSION == "A":
            from orderbook.baseline import BaselineOrderBook as BookClass
        else:
            from orderbook.optimized import OptimizedOrderBook as BookClass

        return project, data_dir, BookClass, "process_event", lambda book: book.canonical_snapshot()

    if submission == "SinghJoga":
        project = REPOSITORY_ROOT / "Submissions" / submission / "Assignment1"
        data_dir = project / "data"
        sys.path.insert(0, str(project))
        if ENGINE_VERSION == "A":
            from orderbook.baseline import OrderBook as BookClass
        else:
            from orderbook.revised import OrderBook as BookClass

        return project, data_dir, BookClass, "process_event", lambda book: book.inspect_book()

    if submission == "LaviBen":
        project = REPOSITORY_ROOT / "Submissions" / submission / "Assignment1"
        data_dir = project / "fixtures" / "supplied"
        sys.path.insert(0, str(project))
        if ENGINE_VERSION == "A":
            from orderbook.baseline import BaselineOrderBook as BookClass
        else:
            from orderbook.revised import RevisedOrderBook as BookClass

        return project, data_dir, BookClass, "ProcessEvent", lambda book: book.InspectBook()

    raise ValueError(f"unknown submission: {submission}")


def normalized_snapshot(snapshot: Any) -> list[dict[str, Any]]:
    if isinstance(snapshot, dict) and set(snapshot) >= {"bids", "asks"}:
        orders = list(snapshot["bids"]) + list(snapshot["asks"])
    elif isinstance(snapshot, list):
        orders = snapshot
    else:
        raise TypeError("unsupported snapshot format")

    normalized = []
    for order in orders:
        sequence = order.get("arrival_seq", order.get("seq"))
        normalized.append(
            {
                "order_id": order["order_id"],
                "side": order["side"],
                "price_ticks": order["price_ticks"],
                "qty_units": order["qty_units"],
                "seq": sequence,
            }
        )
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


def worker(submission: str, scenario: str, repetition: int) -> int:
    project, data_dir, book_class, method_name, inspect = submission_details(submission)
    workload = (data_dir / f"{scenario}_10000.jsonl.gz").resolve(strict=True)
    events = load_events(workload)

    disposable = book_class()
    warm_method = getattr(disposable, method_name)
    for event in events[:WARMUP_EVENTS]:
        warm_method(event)
    del warm_method
    del disposable
    gc.collect()

    book = book_class()
    if book.last_accepted_seq is not None:
        raise AssertionError("fresh measured book has a non-empty sequence state")
    if normalized_snapshot(inspect(book)):
        raise AssertionError("fresh measured book is not empty")

    process_event = getattr(book, method_name)
    started = time.perf_counter()
    for event in events:
        process_event(event)
    engine_seconds = time.perf_counter() - started

    snapshot = normalized_snapshot(inspect(book))
    if submission == "ErtenZeynep":
        module_name = "baseline.py" if ENGINE_VERSION == "A" else "optimized.py"
        implementation_path = project / "04_implementation" / "orderbook" / module_name
        engine_name = "baseline" if ENGINE_VERSION == "A" else "optimized"
    else:
        module_name = "baseline.py" if ENGINE_VERSION == "A" else "revised.py"
        implementation_path = project / "orderbook" / module_name
        engine_name = "baseline" if ENGINE_VERSION == "A" else "revised"
    record = {
        "submission": submission,
        "version": ENGINE_VERSION,
        "engine": engine_name,
        "event_count": len(events),
        "scenario": scenario,
        "seed": 42,
        "repetition": repetition,
        "engine_seconds": engine_seconds,
        "events_per_second": len(events) / engine_seconds,
        "status": "completed",
        "last_accepted_seq": book.last_accepted_seq,
        "final_active_orders": len(snapshot),
        "final_snapshot_digest": stable_digest(snapshot),
        "workload_path": workload.relative_to(REPOSITORY_ROOT).as_posix(),
        "workload_sha256": sha256_file(workload),
        "implementation_path": implementation_path.relative_to(REPOSITORY_ROOT).as_posix(),
        "implementation_sha256": sha256_file(implementation_path),
        "warmup_event_count": WARMUP_EVENTS,
        "timed_region": "fresh book process-event loop only",
        "python_hash_seed": os.environ.get("PYTHONHASHSEED"),
    }
    print(json.dumps(record, sort_keys=True, separators=(",", ":")))
    return 0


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
            "version": f"peer-review-version-{ENGINE_VERSION.lower()}-10k-v1",
            "event_count": EXPECTED_EVENTS,
            "scenarios": list(SCENARIOS),
            "seed": 42,
            "repeats": REPEATS,
            "warmup_events": WARMUP_EVENTS,
            "fresh_process_per_measurement": True,
            "fresh_book_per_measurement": True,
            "input_read_and_parse_excluded": True,
            "round_robin_submission_order": True,
        },
    }


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    scenario_rows = []
    for submission in SUBMISSIONS:
        for scenario in SCENARIOS:
            selected = [
                row["engine_seconds"]
                for row in records
                if row["submission"] == submission and row["scenario"] == scenario
            ]
            if len(selected) != REPEATS:
                raise AssertionError(
                    f"{submission}/{scenario}: expected {REPEATS} rows, got {len(selected)}"
                )
            scenario_rows.append(
                {
                    "submission": submission,
                    "version": ENGINE_VERSION,
                    "event_count": EXPECTED_EVENTS,
                    "scenario": scenario,
                    "repeats": len(selected),
                    "min_seconds": min(selected),
                    "median_seconds": statistics.median(selected),
                    "max_seconds": max(selected),
                }
            )

    submission_rows = []
    for submission in SUBMISSIONS:
        rows = [row for row in scenario_rows if row["submission"] == submission]
        submission_rows.append(
            {
                "submission": submission,
                "version": ENGINE_VERSION,
                "event_count_per_scenario": EXPECTED_EVENTS,
                "scenario_count": len(rows),
                "sum_of_scenario_medians_seconds": sum(
                    row["median_seconds"] for row in rows
                ),
            }
        )

    erten_total = next(
        row["sum_of_scenario_medians_seconds"]
        for row in submission_rows
        if row["submission"] == "ErtenZeynep"
    )
    comparisons = []
    for row in submission_rows:
        if row["submission"] == "ErtenZeynep":
            continue
        comparisons.append(
            {
                "peer": row["submission"],
                "version": ENGINE_VERSION,
                "event_count_per_scenario": EXPECTED_EVENTS,
                "peer_sum_of_medians_seconds": row[
                    "sum_of_scenario_medians_seconds"
                ],
                "erten_sum_of_medians_seconds": erten_total,
                "peer_over_erten_runtime_ratio": row[
                    "sum_of_scenario_medians_seconds"
                ]
                / erten_total,
            }
        )
    return {
        "scenario_summary": scenario_rows,
        "submission_summary": submission_rows,
        "comparisons": comparisons,
    }


def controller() -> int:
    run_id = datetime.now(timezone.utc).strftime(
        f"version_{ENGINE_VERSION.lower()}_10k_%Y%m%dT%H%M%SZ"
    )
    output_dir = RESULTS_ROOT / run_id
    output_dir.mkdir(parents=True, exist_ok=False)
    raw_path = output_dir / "raw_results.jsonl"

    records: list[dict[str, Any]] = []
    worker_environment = os.environ.copy()
    worker_environment["PYTHONHASHSEED"] = "0"
    plan_index = 0
    with raw_path.open("x", encoding="utf-8", newline="\n") as raw_output:
        for repetition in range(1, REPEATS + 1):
            for scenario_index, scenario in enumerate(SCENARIOS):
                offset = (repetition - 1 + scenario_index) % len(SUBMISSIONS)
                order = SUBMISSIONS[offset:] + SUBMISSIONS[:offset]
                for submission in order:
                    plan_index += 1
                    print(
                        f"[{plan_index}/{REPEATS * len(SCENARIOS) * len(SUBMISSIONS)}] "
                        f"{submission} Version {ENGINE_VERSION} {scenario} 10k repetition {repetition}",
                        flush=True,
                    )
                    command = [
                        sys.executable,
                        str(Path(__file__).resolve()),
                        "--worker",
                        "--submission",
                        submission,
                        "--scenario",
                        scenario,
                        "--repetition",
                        str(repetition),
                        "--version",
                        ENGINE_VERSION,
                    ]
                    completed = subprocess.run(
                        command,
                        cwd=REPOSITORY_ROOT,
                        env=worker_environment,
                        capture_output=True,
                        text=True,
                        timeout=180.0,
                        check=False,
                    )
                    if completed.returncode != 0:
                        raise RuntimeError(
                            f"worker failed for {submission}/{scenario}/r{repetition}: "
                            f"{completed.stderr.strip()}"
                        )
                    lines = [line for line in completed.stdout.splitlines() if line.strip()]
                    if len(lines) != 1:
                        raise RuntimeError(
                            f"worker produced {len(lines)} output lines; expected one"
                        )
                    record = json.loads(lines[0])
                    records.append(record)
                    raw_output.write(
                        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
                    )
                    raw_output.flush()
                    os.fsync(raw_output.fileno())

    summary = summarize(records)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_dir / "environment.json").write_text(
        json.dumps(environment_record(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    with (output_dir / "scenario_summary.csv").open(
        "x", encoding="utf-8", newline=""
    ) as target:
        fieldnames = list(summary["scenario_summary"][0])
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary["scenario_summary"])

    print(f"results={output_dir}")
    print(json.dumps(summary["submission_summary"], indent=2))
    print(json.dumps(summary["comparisons"], indent=2))
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--submission", choices=SUBMISSIONS)
    parser.add_argument("--scenario", choices=SCENARIOS)
    parser.add_argument("--repetition", type=int)
    parser.add_argument("--version", choices=("A", "B"), default="A")
    return parser.parse_args()


def main() -> int:
    global ENGINE_VERSION
    args = parse_args()
    ENGINE_VERSION = args.version
    if args.worker:
        if args.submission is None or args.scenario is None or args.repetition is None:
            raise SystemExit("worker arguments are incomplete")
        return worker(args.submission, args.scenario, args.repetition)
    return controller()


if __name__ == "__main__":
    raise SystemExit(main())
