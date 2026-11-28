import numpy as np

def price_american_put(
    s0: float,
    strike: float,
    u: float,
    d: float,
    gross_return: float,
    periods: int,
    return_boundary: bool = False,
):
    """Price an American put using a binomial tree."""
    q = (gross_return - d) / (u - d)
    boundary_tolerance = 1e-12 * max(1.0, strike)

    stock_prices = [0.0] * (periods + 1)
    put_values = [0.0] * (periods + 1)
    exercise_boundary = [None] * (periods + 1)
    stock_prices[0] = s0

    for _ in range(periods):
        stock_prices[0] *= d

    for j in range(1, periods + 1):
        stock_prices[j] = stock_prices[j - 1] * (u / d)

    for j in range(periods + 1):
        put_values[j] = max(strike - stock_prices[j], 0.0)

        if put_values[j] > boundary_tolerance:
            exercise_boundary[periods] = stock_prices[j]
    for t in range(periods - 1, -1, -1):
        boundary_at_t = None

        for j in range(t + 1):
            stock_prices[j] /= d

            continuation_value = (
                q * put_values[j + 1]
                + (1.0 - q) * put_values[j]
            ) / gross_return

            exercise_value = max(
                strike - stock_prices[j],
                0.0,
            )

            if (
                exercise_value > boundary_tolerance
                and exercise_value >= continuation_value
            ):
                boundary_at_t = stock_prices[j]

            put_values[j] = max(
                exercise_value,
                continuation_value,
            )

        exercise_boundary[t] = boundary_at_t

    if return_boundary:
        return put_values[0], exercise_boundary

    return put_values[0]
def price_american_put_numpy(
    s0: float,
    strike: float,
    u: float,
    d: float,
    gross_return: float,
    periods: int,
    return_boundary: bool = False,
):
    """Vectorized American put pricing with O(N) memory."""
    q = (gross_return - d) / (u - d)
    boundary_tolerance = 1e-12 * max(1.0, strike)

    j = np.arange(periods + 1, dtype=float)

    log_stock_prices = (
        np.log(s0)
        + (periods - j) * np.log(d)
        + j * np.log(u)
    )

    stock_prices = np.exp(log_stock_prices)
    put_values = np.maximum(
        strike - stock_prices,
        0.0,
    )

    exercise_boundary = [None] * (periods + 1)

    expiry_exercise_nodes = np.flatnonzero(
        put_values > boundary_tolerance
    )

    if expiry_exercise_nodes.size > 0:
        exercise_boundary[periods] = float(
            stock_prices[expiry_exercise_nodes[-1]]
        )

    for t in range(periods - 1, -1, -1):
        stock_prices[:t + 1] /= d

        continuation_values = (
            q * put_values[1:t + 2]
            + (1.0 - q) * put_values[:t + 1]
        ) / gross_return

        exercise_values = np.maximum(
            strike - stock_prices[:t + 1],
            0.0,
        )

        exercise_nodes = np.flatnonzero(
            (exercise_values > boundary_tolerance)
            & (exercise_values >= continuation_values)
        )

        if exercise_nodes.size > 0:
            exercise_boundary[t] = float(
                stock_prices[exercise_nodes[-1]]
            )

        put_values[:t + 1] = np.maximum(
            exercise_values,
            continuation_values,
        )

    option_value = float(put_values[0])

    if return_boundary:
        return option_value, exercise_boundary

    return option_value
if __name__ == "__main__":
    test_value = price_american_put(
        s0=100.0,
        strike=100.0,
        u=1.2,
        d=0.8,
        gross_return=1.05,
        periods=2,
    )

    expected_value = 7.9932

    print(f"Calculated value: {test_value:.4f}")
    print(f"Expected value:   {expected_value:.4f}")

    assert abs(test_value - expected_value) < 1e-4
    print("Two-period test passed.")
    boundary_value, test_boundary = price_american_put(
        s0=100.0,
        strike=100.0,
        u=1.2,
        d=0.8,
        gross_return=1.05,
        periods=2,
        return_boundary=True,
    )

    print(f"Exercise boundary: {test_boundary}")

    assert abs(boundary_value - expected_value) < 1e-4
    assert test_boundary[0] is None
    assert abs(test_boundary[1] - 80.0) < 1e-10
    assert abs(test_boundary[2] - 96.0) < 1e-10

    print("Boundary test passed.")   
    numpy_value, numpy_boundary = price_american_put_numpy(
        s0=100.0,
        strike=100.0,
        u=1.2,
        d=0.8,
        gross_return=1.05,
        periods=2,
        return_boundary=True,
    )

    print(f"NumPy value:       {numpy_value:.4f}")
    print(f"NumPy boundary:    {numpy_boundary}")

    assert abs(numpy_value - expected_value) < 1e-4
    assert numpy_boundary[0] is None
    assert abs(numpy_boundary[1] - 80.0) < 1e-10
    assert abs(numpy_boundary[2] - 96.0) < 1e-10

    print("NumPy test passed.")