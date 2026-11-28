import csv
import math
import time
import tracemalloc
from datetime import datetime
from pathlib import Path

from price_american_put import price_american_put_numpy


REPO_ROOT = Path(__file__).resolve().parents[3]
BTC_PATH = REPO_ROOT / "Class3" / "data" / "hourly" / "BTCUSDT.csv"
WINDOW_PERIODS = None


def load_price_window(path: Path, periods=None):
    """Load the last periods + 1 prices from a CSV file."""
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    if periods is None:
        window = rows
    else:
        window = rows[-(periods + 1):]

    timestamps = [row["timestamp_utc"] for row in window]
    prices = [float(row["close"]) for row in window]

    return timestamps, prices


if __name__ == "__main__":
    timestamps, prices = load_price_window(
        path=BTC_PATH,
        periods=WINDOW_PERIODS,
    )

    periods = len(prices) - 1

    log_returns = [
        math.log(prices[t] / prices[t - 1])
        for t in range(1, len(prices))
    ]

    mean_log_return = sum(log_returns) / periods

    squared_deviations = [
        (return_value - mean_log_return) ** 2
        for return_value in log_returns
    ]

    hourly_volatility = math.sqrt(
        sum(squared_deviations) / (periods - 1)
    )

    u = math.exp(hourly_volatility)
    d = 1.0 / u
    start_time = datetime.fromisoformat(
        timestamps[0].replace("Z", "+00:00")
    )
    end_time = datetime.fromisoformat(
        timestamps[-1].replace("Z", "+00:00")
    )

    seconds_per_year = 365 * 24 * 60 * 60
    time_in_years = (
        end_time - start_time
    ).total_seconds() / seconds_per_year

    annual_risk_free_rate = 0.04

    gross_return = math.exp(
        annual_risk_free_rate * time_in_years / periods
    )

    q = (gross_return - d) / (u - d)
    algorithm_start = time.perf_counter()
    american_put_value, exercise_boundary = price_american_put_numpy(
        s0=prices[0],
        strike=prices[0],
        u=u,
        d=d,
        gross_return=gross_return,
        periods=periods,
        return_boundary=True,
    )
    elapsed_seconds = time.perf_counter() - algorithm_start
    tracemalloc.start()

    memory_value, memory_boundary = price_american_put_numpy(
        s0=prices[0],
        strike=prices[0],
        u=u,
        d=d,
        gross_return=gross_return,
        periods=periods,
        return_boundary=True,
    )

    current_memory, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    peak_memory_mib = peak_memory / (1024 ** 2)

    assert abs(memory_value - american_put_value) < 1e-6
    boundary_count = sum(
        boundary is not None
        for boundary in exercise_boundary
    )
    exercise_index = None

    for t, (market_price, boundary) in enumerate(
        zip(prices, exercise_boundary)
    ):
        if (
            boundary is not None
            and market_price <= boundary
        ):
            exercise_index = t
            break    
    print(f"Number of periods: {periods}")
    print(f"P0: {timestamps[0]}, {prices[0]:.2f}")
    print(f"PN: {timestamps[-1]}, {prices[-1]:.2f}")
    print(f"Mean hourly log return: {mean_log_return:.10f}")
    print(f"Hourly volatility s:     {hourly_volatility:.10f}")
    print(f"Up factor u:             {u:.10f}")
    print(f"Down factor d:           {d:.10f}")
    print(f"Time in years T:         {time_in_years:.10f}")
    print(f"Gross return R:          {gross_return:.10f}")
    print(f"Risk-neutral q:          {q:.10f}")
    print(f"American put value:      {american_put_value:.4f}")
    print(f"Algorithm seconds:       {elapsed_seconds:.4f}")
    print(f"Peak traced memory MiB:  {peak_memory_mib:.4f}")
    print(
        f"Dates with a boundary:   "
        f"{boundary_count} / {len(exercise_boundary)}"
    )
    print(f"Boundary at t=0:         {exercise_boundary[0]}")
    print(
        f"Boundary at t=N/2:       "
        f"{exercise_boundary[periods // 2]}"
    )
    print(f"Boundary at t=N:         {exercise_boundary[-1]}")
    if exercise_index is None:
        print("Realized exercise:       never")
    else:
        exercise_price = prices[exercise_index]
        exercise_payoff = prices[0] - exercise_price

        print(f"Exercise t:              {exercise_index}")
        print(
            f"Exercise date:           "
            f"{timestamps[exercise_index]}"
        )
        print(f"Market price at exercise:{exercise_price:.2f}")
        print(
            f"Boundary at exercise:    "
            f"{exercise_boundary[exercise_index]:.2f}"
        )
        print(f"Exercise payoff:         {exercise_payoff:.2f}")   
    assert d < gross_return < u
    assert 0.0 < q < 1.0

    if WINDOW_PERIODS is not None:
        assert periods == WINDOW_PERIODS