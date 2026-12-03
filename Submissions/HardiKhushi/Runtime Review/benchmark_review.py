#!/usr/bin/env python3
"""Comparable serial benchmarks of untouched Assignment1 engine copies.

No third-party packages. Run --prepare first, then run normally. Outputs are
append-only; a second benchmark requires a new --output directory.
"""
import argparse
import csv
import gc
import gzip
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import random
import shutil
import signal
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
SUBMISSIONS = HERE.parent.parent
STUDENTS = ("HardiKhushi", "LiuHaina", "WelscherYannick")
SCENARIOS = ("buildup", "crowded", "mixed", "sweep", "cancel_churn")
ENGINES = {
    "HardiKhushi": {"baseline": ("orderbook.baseline", "OrderBook"),
                    "revised": ("orderbook.revised", "OrderBook")},
    "LiuHaina": {"baseline": ("lob.version_a", "OrderBook"),
                 "revised": ("lob.version_b", "OrderBook")},
    "WelscherYannick": {"baseline": ("lob.book_a", "BookA"),
                       "revised": ("lob.book_b", "BookB")},
}


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare():
    """Copy only Python sources/tests, without ever executing peer originals."""
    manifest_path = HERE / "results" / "sources.json"
    if manifest_path.exists():
        raise SystemExit("Source snapshots already exist; refusing to overwrite provenance.")
    records = []
    for student in STUDENTS:
        original = SUBMISSIONS / student / "Assignment1"
        target = HERE / "sources" / student
        for src in sorted(original.rglob("*.py")):
            rel = src.relative_to(original)
            # Main engines, generator, supplied tests and their local dependencies.
            if len(rel.parts) > 1 and rel.parts[0] not in ("orderbook", "lob", "tests"):
                continue
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            records.append({"student": student, "relative_path": str(rel),
                            "original": str(src.relative_to(SUBMISSIONS.parent)),
                            "sha256": file_hash(src), "copy_sha256": file_hash(dst)})
        for filename in ("worked_example.jsonl", "worked_expected.json"):
            src = original / "data" / filename
            dst = target / "data" / filename
            dst.parent.mkdir(exist_ok=True)
            shutil.copyfile(src, dst)
            records.append({"student": student, "relative_path": "data/" + filename,
                            "original": str(src.relative_to(SUBMISSIONS.parent)),
                            "sha256": file_hash(src), "copy_sha256": file_hash(dst)})
    dump(manifest_path, records)
    print(f"Preserved {len(records)} source and fixture files in local copies.", flush=True)


def load_engine(student, version):
    sys.path.insert(0, str(HERE / "sources" / student))
    module, classname = ENGINES[student][version]
    cls = getattr(importlib.import_module(module), classname)
    method = "process_event" if student == "LiuHaina" else "process"
    inspect = "inspect" if student == "HardiKhushi" else "inspect_book"
    return cls, method, inspect


def load_events(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt") as stream:
        return [json.loads(line) for line in stream if line.strip()]


class TrialTimeout(Exception):
    pass


def alarm_handler(signum, frame):
    raise TrialTimeout()


def worker(args):
    cls, method, inspect = load_engine(args.student, args.version)
    rows = load_events(args.input)
    original_input_hash = digest(rows)
    signal.signal(signal.SIGALRM, alarm_handler)
    trials = []
    for repeat in range(args.repeats + 1):
        gc.collect()
        book = cls()
        process = getattr(book, method)
        started = time.perf_counter()
        try:
            signal.setitimer(signal.ITIMER_REAL, args.timeout)
            started = time.perf_counter()
            for event in rows:
                last_result = process(event)
            elapsed = time.perf_counter() - started
            signal.setitimer(signal.ITIMER_REAL, 0)
            trials.append({"repeat": repeat, "phase": "warmup" if repeat == 0 else "measured",
                           "status": "ok", "seconds": elapsed,
                           "final_book_sha256": digest(getattr(book, inspect)()),
                           "last_result_sha256": digest(last_result)})
        except TrialTimeout:
            signal.setitimer(signal.ITIMER_REAL, 0)
            trials.append({"repeat": repeat, "phase": "warmup" if repeat == 0 else "measured",
                           "status": "timeout", "seconds": None,
                           "observed_wall_seconds": time.perf_counter() - started,
                           "limit_seconds": args.timeout})
            break
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        del process, book
    assert digest(rows) == original_input_hash, "Engine changed benchmark input"
    print(json.dumps({"trials": trials, "input_unchanged": True}))


def correctness_worker(args):
    cls, method, inspect = load_engine(args.student, args.version)
    spec = importlib.util.spec_from_file_location("review_generator", HERE / "sources/HardiKhushi/generate_orders.py")
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    outputs = {}
    for scenario in SCENARIOS:
        for seed in (42, 43, 44):
            rows = list(generator.events(scenario, 1000, seed, 1000))
            before = digest(rows)
            book = cls()
            process = getattr(book, method)
            hasher = hashlib.sha256()
            for row in rows:
                result = process(row)
                assert result["status"] != "rejected", result
                hasher.update(json.dumps(result, sort_keys=True, separators=(",", ":")).encode())
            assert before == digest(rows)
            outputs[f"{scenario}/{seed}"] = {"all_results_sha256": hasher.hexdigest(),
                                              "final_book_sha256": digest(getattr(book, inspect)())}
    book = cls()
    for event in load_events(HERE / "sources/HardiKhushi/data/worked_example.jsonl"):
        result = getattr(book, method)(event)
    expected = json.loads((HERE / "sources/HardiKhushi/data/worked_expected.json").read_text())
    assert result == expected["market_sell_result"]
    assert getattr(book, inspect)() == expected["remaining_orders"]
    print(json.dumps({"worked_example": "passed", "event_calls": 15000, "cases": outputs}))


def run_worker(arguments, timeout=120):
    result = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), *arguments],
                            cwd=HERE, capture_output=True, text=True, timeout=timeout,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"})
    if result.returncode:
        raise RuntimeError(f"Worker failed ({result.returncode}): {result.stderr[-6000:]}")
    return json.loads(result.stdout)


def verify_sources():
    records = json.loads((HERE / "results/sources.json").read_text())
    for item in records:
        assert file_hash(SUBMISSIONS.parent / item["original"]) == item["sha256"], item
        assert file_hash(HERE / "sources" / item["student"] / item["relative_path"]) == item["sha256"], item
    return len(records)


def run(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if (out / "raw_trials.jsonl").exists():
        raise SystemExit("Refusing to overwrite an existing benchmark. Choose --output.")
    verify_sources()
    environment = {
        "started_utc": datetime.now(timezone.utc).isoformat(), "python": sys.version,
        "executable": sys.executable, "os": platform.platform(), "machine": platform.machine(),
        "cpu_count": os.cpu_count(), "timer": "time.perf_counter", "hash_seed": 0,
        "sizes": args.sizes, "seeds": args.seeds, "scenarios": list(SCENARIOS),
        "levels": 1000, "measured_repeats": args.repeats, "full_stream_warmups": 1,
        "timeout_per_trial_seconds": args.timeout, "gc_enabled": gc.isenabled(),
        "timed_region": "Bound process method called for each preloaded event; discard results.",
        "excluded": "Process startup, imports, input generation/parsing, GC collection, empty-book construction, snapshots and validation.",
        "execution": "One engine worker at a time; seeded shuffle of six engines within each workload.",
        "ranking": "Revised engines; arithmetic mean of the five per-scenario medians at each size. Each scenario median pools five repeats for each of three seeds. Incomplete engines unranked.",
        "benchmark_script_sha256": file_hash(Path(__file__)),
    }
    dump(out / "environment.json", environment)
    correctness = {}
    reference = None
    for student in STUDENTS:
        for version in ("baseline", "revised"):
            key = student + "/" + version
            checked = run_worker(["--correctness-worker", "--student", student, "--version", version])
            if reference is None:
                reference = checked["cases"]
            assert checked["cases"] == reference, f"Cross-engine disagreement: {key}"
            correctness[key] = checked
            print(f"Correctness {key}: worked example and 15,000 event results agree", flush=True)
    dump(out / "correctness.json", correctness)
    spec = importlib.util.spec_from_file_location("review_generator", HERE / "sources/HardiKhushi/generate_orders.py")
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    inputs = []
    groups = []
    rng = random.Random(20261203)
    for size in args.sizes:
        for scenario in SCENARIOS:
            for seed in args.seeds:
                path = HERE / "data" / f"{scenario}_{size}_seed{seed}.jsonl.gz"
                if path.exists():
                    raise RuntimeError(f"Input already exists: {path}")
                generator.write_stream(path, generator.events(scenario, size, seed, 1000))
                inputs.append({"path": str(path.relative_to(HERE)), "sha256": file_hash(path),
                               "scenario": scenario, "events": size, "seed": seed, "levels": 1000,
                               "generator": "sources/HardiKhushi/generate_orders.py"})
                dump(out / "inputs.json", inputs)
                order = [(s, v) for s in STUDENTS for v in ("baseline", "revised")]
                rng.shuffle(order)
                for student, version in order:
                    print(f"Timing {size:,} {scenario} seed={seed} {student}/{version}", flush=True)
                    result = run_worker(["--worker", "--student", student, "--version", version,
                                         "--input", str(path), "--repeats", str(args.repeats),
                                         "--timeout", str(args.timeout)],
                                        timeout=(args.repeats + 1) * args.timeout + 60)
                    group = {"student": student, "version": version, "scenario": scenario,
                             "events": size, "seed": seed, "input_sha256": inputs[-1]["sha256"], **result}
                    with (out / "raw_trials.jsonl").open("a") as stream:
                        stream.write(json.dumps(group) + "\n")
                    groups.append(group)
                    measured = [t["seconds"] for t in group["trials"] if t["phase"] == "measured" and t["status"] == "ok"]
                    print("  " + (f"median {statistics.median(measured):.6f}s" if measured else "stopped at trial limit; no full measured sample"), flush=True)
    dump(out / "inputs.json", inputs)
    # Every completed replay must end in the same canonical state and result.
    agreement = {}
    for group in groups:
        key = (group["events"], group["scenario"], group["seed"])
        for trial in group["trials"]:
            if trial["status"] == "ok":
                signature = (trial["final_book_sha256"], trial["last_result_sha256"])
                assert agreement.setdefault(key, signature) == signature, f"Final-state disagreement {key}"
    dump(out / "verification.json", {
        "original_and_copied_files_unchanged": verify_sources(),
        "small_stream_all_event_results_agree": True,
        "small_stream_event_calls": 90000,
        "completed_replay_final_states_agree": True,
        "input_mutation_checks_passed": all(g["input_unchanged"] for g in groups),
        "configurations": len(groups), "completed_utc": datetime.now(timezone.utc).isoformat(),
    })
    environment["finished_utc"] = datetime.now(timezone.utc).isoformat()
    dump(out / "environment.json", environment)
    print("Benchmark finished; source hashes and final-state agreement verified.", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--worker", action="store_true")
    p.add_argument("--correctness-worker", action="store_true")
    p.add_argument("--student", choices=STUDENTS)
    p.add_argument("--version", choices=("baseline", "revised"))
    p.add_argument("--input", type=Path)
    p.add_argument("--sizes", nargs="+", type=int, default=[10000, 100000])
    p.add_argument("--seeds", nargs="+", type=int, default=[42, 43, 44])
    p.add_argument("--repeats", type=int, default=5)
    p.add_argument("--timeout", type=float, default=10)
    p.add_argument("--output", type=Path, default=HERE / "results")
    args = p.parse_args()
    if args.prepare:
        prepare()
    elif args.worker:
        worker(args)
    elif args.correctness_worker:
        correctness_worker(args)
    else:
        run(args)


if __name__ == "__main__":
    main()
