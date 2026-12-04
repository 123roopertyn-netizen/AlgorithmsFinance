"""Isolated variants of the two Class 6 pricers; no per-draw experiment switches."""
from io import StringIO
from itertools import zip_longest
from math import exp, inf, isfinite, log, nextafter, sqrt
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import csv
import inspect
import random
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import price_call as mc
import test_price_call as tests

CASE = (100, 100, 0.04, 0.20, 1)
ORIGINALS = {'sums': mc.price_call_mc, 'welford': mc.price_call_mc_welford}
GEN = mc.normal_draws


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
    inverse = mc.NormalDist().inv_cdf
    for _ in range(m):
        u = uniform()
        while u == 0.0:
            u = uniform()
        yield inverse(u)


def variant(method, revision):
    # Apply just the named edits to a source copy, before timing. This keeps
    # each timed loop free of experiment flags and preserves the two originals.
    original = ORIGINALS[method]
    source = inspect.getsource(original)
    if revision == 'original':
        return original, source
    threshold = 'threshold' in revision
    skip = 'skip' in revision
    conditional = 'conditional' in revision
    if threshold:
        anchor = '    discount = exp(-r * T)'
        source = source.replace(anchor, anchor + '\n    cutoff = zero_cutoff(S0, K, drift, vol)\n'
                                '    if cutoff is None:\n        return original(S0, K, r, sigma, T, draws)')
    old = 'payoff = discount * max(S0 * exp(drift + vol * z) - K, 0.0)'
    payoff = old
    if conditional:
        payoff = ('intrinsic = S0 * exp(drift + vol * z) - K\n'
                  'payoff = 0.0 if intrinsic <= 0.0 else discount * intrinsic')
    if threshold:
        if skip:
            payoff = 'if z <= cutoff:\n    continue\n' + payoff
        else:
            payoff = 'if z <= cutoff:\n    payoff = 0.0\nelse:\n' + indent(payoff, 4)
    if skip:
        payoff += '\nif payoff == 0.0:\n    continue'
    assert source.count('        ' + old) == 1
    source = source.replace('        ' + old, indent(payoff, 8))
    scope = dict(vars(mc), zero_cutoff=zero_cutoff, original=original)
    exec(source, scope)
    return scope[original.__name__], source


def indent(text, width):
    return '\n'.join(' ' * width + line for line in text.splitlines())


def check(price, generator, original):
    with patch.object(mc, 'price_call_mc', price), patch.object(mc, 'normal_draws', generator):
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        result = unittest.TextTestRunner(stream=StringIO()).run(suite)
        if result.testsRun != 11 or not result.wasSuccessful():
            raise AssertionError((result.errors, result.failures))
    # Compare both outputs exactly. Include constant, mixed and one-shot inputs.
    for S0, K in ((100, 100), (80, 120), (120, 80), (1e-9, 3e-9), (0.03, 1.7)):
        for r, sigma, T in ((0.04, .2, 1), (-.03, .7, .25)):
            args = (S0, K, r, sigma, T)
            drift, vol = (r - sigma*sigma/2)*T, sigma*sqrt(T)
            z = (log(K/S0) - drift) / vol
            left = right = z
            near = [z, z-1e-10, z+1e-10]
            for _ in range(8):
                left, right = nextafter(left, -inf), nextafter(right, inf)
                near.extend((left, right))
            for draws in (near, [-5, *near, 4, -2]):
                assert original(*args, iter(draws)) == price(*args, iter(draws))
            for draw in near:
                pair = [draw, draw]
                assert original(*args, iter(pair)) == price(*args, iter(pair))


def main():
    variants = {}
    for method, original in ORIGINALS.items():
        revisions = ['original', 'threshold', 'conditional', 'threshold_conditional']
        if method == 'sums':
            revisions += ['threshold_skip', 'threshold_skip_conditional']
        for revision in revisions:
            price, _ = variant(method, revision)
            for gen_name, generator in (('original', GEN), ('bound', bound_draws)):
                check(price, generator, original)
                variants[method, revision, gen_name] = price, generator
    for m in (100_000, 1_000_000):
        assert all(a == b for a,b in zip_longest(GEN(m,42), bound_draws(m,42)))
    print(f'{len(variants)} configurations passed the 11 tests and boundary checks; both draw streams agree.', flush=True)
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE/'raw.csv'
    with destination.open('x', newline='', encoding='utf-8') as out:
        writer = csv.writer(out)
        writer.writerow(('method','revision','generator','m','repeat','generation_s','estimation_s','total_s','estimate','se'))
        for m in (100_000, 1_000_000):
            reference_draws = list(GEN(m, 42))
            reference = {name: fn(*CASE, reference_draws) for name, fn in ORIGINALS.items()}
            del reference_draws
            for repeat in range(4):
                order = list(variants)
                random.Random(m + repeat).shuffle(order)
                for key in order:
                    price, generator = variants[key]
                    start = perf_counter()
                    draws = list(generator(m, 42))
                    ready = perf_counter()
                    estimate, se = price(*CASE, draws)
                    end = perf_counter()
                    del draws
                    assert (estimate, se) == reference[key[0]], key
                    if repeat:
                        writer.writerow((*key,m,repeat,ready-start,end-ready,end-start,estimate,se))
                out.flush()
            print(f'{m:,} paths complete', flush=True)


if __name__ == '__main__':
    main()
