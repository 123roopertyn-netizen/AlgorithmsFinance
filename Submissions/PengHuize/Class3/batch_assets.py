import csv
import math
import time
import tracemalloc
from bisect import bisect_left
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from price_american_put import price_american_put_numpy


REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "Class3" / "data" / "hourly"
RESULTS_DIR = Path(__file__).resolve().parent / "results"

ANNUAL_RISK_FREE_RATE = 0.04
SECONDS_PER_YEAR = 365 * 24 * 60 * 60


def parse_timestamp(timestamp_text: str):
    return datetime.fromisoformat(
        timestamp_text.replace("Z", "+00:00")
    )


def load_asset(path: Path):
    timestamps = []
    prices = []

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            timestamps.append(
                parse_timestamp(row["timestamp_utc"])
            )
            prices.append(float(row["close"]))

    return timestamps, prices


def select_window(timestamps, prices, days):
    if days is None:
        return timestamps, prices

    cutoff = timestamps[-1] - timedelta(days=days)
    start_index = bisect_left(timestamps, cutoff)

    return timestamps[start_index:], prices[start_index:]


def prepare_asset(path: Path, window_name: str, days):
    timestamps, prices = load_asset(path)
    timestamps, prices = select_window(
        timestamps,
        prices,
        days,
    )

    periods = len(prices) - 1

    if periods < 2:
        raise ValueError(
            f"{path.stem} has too few prices"
        )

    price_array = np.asarray(prices, dtype=float)
    log_returns = np.diff(np.log(price_array))

    hourly_volatility = float(
        np.std(log_returns, ddof=1)
    )

    u = math.exp(hourly_volatility)
    d = 1.0 / u

    time_in_years = (
        timestamps[-1] - timestamps[0]
    ).total_seconds() / SECONDS_PER_YEAR

    gross_return = math.exp(
        ANNUAL_RISK_FREE_RATE
        * time_in_years
        / periods
    )

    q = (gross_return - d) / (u - d)

    if not d < gross_return < u:
        raise ValueError(
            f"No-arbitrage condition failed for {path.stem}"
        )

    return {
        "window": window_name,
        "symbol": path.stem,
        "periods": periods,
        "start_time": timestamps[0].isoformat(),
        "end_time": timestamps[-1].isoformat(),
        "time_years": time_in_years,
        "s0": prices[0],
        "strike": prices[0],
        "hourly_volatility": hourly_volatility,
        "u": u,
        "d": d,
        "gross_return": gross_return,
        "q": q,
    }


def price_all(prepared_assets):
    results = []

    for asset in prepared_assets:
        asset_start = time.perf_counter()

        option_value = price_american_put_numpy(
            s0=asset["s0"],
            strike=asset["strike"],
            u=asset["u"],
            d=asset["d"],
            gross_return=asset["gross_return"],
            periods=asset["periods"],
        )

        asset_seconds = time.perf_counter() - asset_start

        result = dict(asset)
        result["option_value"] = option_value
        result["asset_seconds"] = asset_seconds
        results.append(result)

    return results


def measure_run(prepared_assets):
    run_start = time.perf_counter()
    results = price_all(prepared_assets)
    elapsed_seconds = time.perf_counter() - run_start

    tracemalloc.start()
    memory_results = price_all(prepared_assets)
    _, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    for timed, measured in zip(results, memory_results):
        assert math.isclose(
            timed["option_value"],
            measured["option_value"],
            rel_tol=1e-12,
        )

    summary = {
        "window": prepared_assets[0]["window"],
        "number_assets": len(prepared_assets),
        "minimum_N": min(
            asset["periods"]
            for asset in prepared_assets
        ),
        "maximum_N": max(
            asset["periods"]
            for asset in prepared_assets
        ),
        "seconds": elapsed_seconds,
        "peak_memory_mib": peak_memory / (1024 ** 2),
    }

    return results, summary


def write_csv(path: Path, rows):
    with path.open(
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


if __name__ == "__main__":
    asset_files = sorted(
        path
        for path in DATA_DIR.glob("*.csv")
        if path.name != "SP500.csv"
    )

    assert len(asset_files) == 40

    run_definitions = [
        ("one_year", 365),
        ("five_years", None),
    ]

    all_results = []
    performance_summaries = []

    for window_name, days in run_definitions:
        print(f"Preparing {window_name}...")

        prepared_assets = [
            prepare_asset(path, window_name, days)
            for path in asset_files
        ]

        print(f"Pricing {window_name}...")

        results, summary = measure_run(
            prepared_assets
        )

        all_results.extend(results)
        performance_summaries.append(summary)

        print(
            f"{window_name}: "
            f"{summary['number_assets']} assets, "
            f"N={summary['minimum_N']}–"
            f"{summary['maximum_N']}, "
            f"{summary['seconds']:.4f} seconds, "
            f"{summary['peak_memory_mib']:.4f} MiB"
        )

    RESULTS_DIR.mkdir(exist_ok=True)

    write_csv(
        RESULTS_DIR / "asset_prices.csv",
        all_results,
    )
    write_csv(
        RESULTS_DIR / "performance_summary.csv",
        performance_summaries,
    )

    print(f"Results written to {RESULTS_DIR}")