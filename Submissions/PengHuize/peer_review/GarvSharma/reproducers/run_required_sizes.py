import argparse
import csv
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path


SCENARIOS = (
    "buildup",
    "crowded",
    "mixed",
    "sweep",
    "cancel_churn",
)
SIZES = (10_000, 100_000)
VERSIONS = ("A", "B")
SEED = 42


def git_output(target: Path, *arguments):
    return subprocess.check_output(
        ["git", "-C", str(target), *arguments],
        text=True,
    ).strip()


def write_summary(raw_path: Path, summary_path: Path):
    records = [
        json.loads(line)
        for line in raw_path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    rows = []

    for size in SIZES:
        for scenario in SCENARIOS:
            for version in VERSIONS:
                replay_rows = [
                    row
                    for row in records
                    if row.get("phase") == "replay"
                    and row.get("event_count") == size
                    and row.get("scenario") == scenario
                    and row.get("version") == version
                ]

                completed = [
                    row
                    for row in replay_rows
                    if row.get("status") == "ok"
                ]

                rows.append(
                    {
                        "version": version,
                        "scenario": scenario,
                        "event_count": size,
                        "repeats_recorded": len(replay_rows),
                        "completed_repeats": len(completed),
                        "status": (
                            "ok"
                            if len(completed) == len(replay_rows)
                            else "stopped"
                        ),
                        "median_seconds": (
                            statistics.median(
                                row["elapsed_seconds"]
                                for row in completed
                            )
                            if completed
                            else ""
                        ),
                        "maximum_completed_events": max(
                            (
                                row.get(
                                    "completed_events",
                                    0,
                                )
                                for row in replay_rows
                            ),
                            default=0,
                        ),
                    }
                )

    with summary_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--target",
        type=Path,
        required=True,
        help="Garv Assignment1 directory at the audited commit",
    )
    parser.add_argument(
        "--limit",
        type=float,
        default=3.0,
    )
    args = parser.parse_args()

    target = args.target.resolve()

    if git_output(target, "status", "--short"):
        raise SystemExit(
            "Audited worktree is not clean."
        )

    audited_commit = git_output(
        target,
        "rev-parse",
        "HEAD",
    )

    evidence_dir = (
        Path(__file__).resolve().parents[1]
        / "evidence"
    )
    run_dir = evidence_dir / "required_run"
    data_dir = run_dir / "generated_data"
    results_dir = run_dir / "results"
    raw_path = results_dir / "raw.jsonl"

    if raw_path.exists():
        raise SystemExit(
            f"Refusing to overwrite {raw_path}"
        )

    data_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, str(target))

    import benchmark
    from generate_orders import events, write_stream

    benchmark.RESULTS = results_dir

    started = time.perf_counter()

    for size in SIZES:
        for scenario in SCENARIOS:
            data_path = data_dir / (
                f"{scenario}_{size}_seed{SEED}.jsonl.gz"
            )

            write_stream(
                data_path,
                events(
                    scenario,
                    size,
                    SEED,
                    1000,
                ),
            )

            for version in VERSIONS:
                print(
                    f"Running {version} "
                    f"{scenario} {size}",
                    flush=True,
                )

                benchmark.run_stream(
                    version=version,
                    scenario=scenario,
                    seed=SEED,
                    size=size,
                    path=data_path,
                    limit=args.limit,
                )

            data_path.unlink()

    elapsed_seconds = time.perf_counter() - started

    if git_output(target, "status", "--short"):
        raise SystemExit(
            "Audited worktree changed during the run."
        )

    metadata = {
        "reviewer": "Huize Peng",
        "reviewed_student": "Garv Sharma",
        "audited_commit": audited_commit,
        "python": sys.version,
        "platform": platform.platform(),
        "sizes": list(SIZES),
        "versions": list(VERSIONS),
        "scenarios": list(SCENARIOS),
        "seed": SEED,
        "phase_limit_seconds": args.limit,
        "elapsed_seconds": elapsed_seconds,
    }

    (
        run_dir / "review_metadata.json"
    ).write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8",
    )

    write_summary(
        raw_path,
        run_dir / "summary.csv",
    )

    data_dir.rmdir()

    print(
        f"Finished in {elapsed_seconds:.2f} seconds"
    )
    print(f"Evidence: {run_dir}")


if __name__ == "__main__":
    main()