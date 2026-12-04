import random
from math import exp, log, sqrt
from statistics import NormalDist


def normal_draws(m, seed):
    """Yield m independent pseudorandom normal draws by inverse CDF."""
    rng = random.Random(seed)
    inverse = NormalDist().inv_cdf
    for _ in range(m):
        u = rng.random()
        while u == 0.0:
            u = rng.random()
        yield inverse(u)


def _check_inputs(S0, K, sigma, T):
    if not (S0 > 0 and K > 0 and sigma > 0 and T > 0):
        raise ValueError("S0, K, sigma and T must be positive")


def price_call_mc(S0, K, r, sigma, T, draws):
    """Estimate the discounted call payoff and its standard error in one pass."""
    _check_inputs(S0, K, sigma, T)
    drift = (r - sigma * sigma / 2) * T
    vol = sigma * sqrt(T)
    discount = exp(-r * T)
    total = squares = 0.0
    m = 0
    for m, z in enumerate(draws, 1):
        payoff = discount * max(S0 * exp(drift + vol * z) - K, 0.0)
        total += payoff
        squares += payoff * payoff
    if m < 2:
        raise ValueError("at least two draws are required")
    mean = total / m
    # Roundoff can push the sums-based variance just below zero.
    variance = max(squares - m * mean * mean, 0.0) / (m - 1)
    return mean, sqrt(variance / m)


def black_scholes_call(S0, K, r, sigma, T):
    """Closed-form value of a European call on a non-dividend-paying stock."""
    _check_inputs(S0, K, sigma, T)
    vol = sigma * sqrt(T)
    d1 = (log(S0 / K) + (r + sigma * sigma / 2) * T) / vol
    cdf = NormalDist().cdf
    return S0 * cdf(d1) - K * exp(-r * T) * cdf(d1 - vol)


def price_call_mc_welford(S0, K, r, sigma, T, draws):
    """Estimate price and standard error with Welford's online sample variance."""
    _check_inputs(S0, K, sigma, T)
    drift = (r - sigma * sigma / 2) * T
    vol = sigma * sqrt(T)
    discount = exp(-r * T)
    mean = m2 = 0.0
    m = 0
    for m, z in enumerate(draws, 1):
        payoff = discount * max(S0 * exp(drift + vol * z) - K, 0.0)
        delta = payoff - mean
        mean += delta / m
        m2 += delta * (payoff - mean)
    if m < 2:
        raise ValueError("at least two draws are required")
    return mean, sqrt(m2 / (m - 1) / m)


def grid_draws(m):
    """Yield the normal quantile at the midpoint of each equal-probability bin."""
    inverse = NormalDist().inv_cdf
    for i in range(1, m + 1):
        yield inverse((i - 0.5) / m)
