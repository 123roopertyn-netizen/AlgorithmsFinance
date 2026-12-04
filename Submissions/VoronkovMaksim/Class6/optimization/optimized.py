"""Measured Class 6 alternatives to the required running-sums and Welford pricers."""
import random
from math import exp, inf, isfinite, log, sqrt
from statistics import NormalDist

from price_call import _check_inputs, price_call_mc, price_call_mc_welford


def zero_cutoff(S0, K, drift, vol):
    # Confirm the floating-point payoff at the proposed boundary. Monotonicity
    # then guarantees zero below it. Fall back if certification is impossible.
    if not (isfinite(vol) and vol > 0 and isfinite(drift)):
        return None
    ratio = K / S0
    if not (0 < ratio < inf):
        return None
    z = (log(ratio) - drift) / vol
    if not isfinite(z):
        return None
    try:
        if S0 * exp(drift + vol * z) <= K:
            return z
    except OverflowError:
        pass
    return None


def bound_draws(m, seed):
    uniform = random.Random(seed).random
    inverse = NormalDist().inv_cdf
    for _ in range(m):
        u = uniform()
        while u == 0.0:
            u = uniform()
        yield inverse(u)


def price_call_mc_fast(S0, K, r, sigma, T, draws):
    """Estimate the discounted call payoff and its standard error in one pass."""
    _check_inputs(S0, K, sigma, T)
    drift = (r - sigma * sigma / 2) * T
    vol = sigma * sqrt(T)
    discount = exp(-r * T)
    cutoff = zero_cutoff(S0, K, drift, vol)
    if cutoff is None:
        return price_call_mc(S0, K, r, sigma, T, draws)
    total = squares = 0.0
    m = 0
    for m, z in enumerate(draws, 1):
        if z <= cutoff:
            continue
        intrinsic = S0 * exp(drift + vol * z) - K
        payoff = 0.0 if intrinsic <= 0.0 else discount * intrinsic
        if payoff == 0.0:
            continue
        total += payoff
        squares += payoff * payoff
    if m < 2:
        raise ValueError("at least two draws are required")
    mean = total / m
    # Roundoff can push the sums-based variance just below zero.
    variance = max(squares - m * mean * mean, 0.0) / (m - 1)
    return mean, sqrt(variance / m)


def price_call_mc_welford_fast(S0, K, r, sigma, T, draws):
    """Estimate price and standard error with Welford's online sample variance."""
    _check_inputs(S0, K, sigma, T)
    drift = (r - sigma * sigma / 2) * T
    vol = sigma * sqrt(T)
    discount = exp(-r * T)
    cutoff = zero_cutoff(S0, K, drift, vol)
    if cutoff is None:
        return price_call_mc_welford(S0, K, r, sigma, T, draws)
    mean = m2 = 0.0
    m = 0
    for m, z in enumerate(draws, 1):
        if z <= cutoff:
            payoff = 0.0
        else:
            payoff = discount * max(S0 * exp(drift + vol * z) - K, 0.0)
        delta = payoff - mean
        mean += delta / m
        m2 += delta * (payoff - mean)
    if m < 2:
        raise ValueError("at least two draws are required")
    return mean, sqrt(m2 / (m - 1) / m)
