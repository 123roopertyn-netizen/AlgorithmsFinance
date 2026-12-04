import math
import statistics
import unittest
from unittest.mock import patch

import price_call as mc


CASE = (100, 100, 0.04, 0.20, 1)
TRACE = (0.5, -1.0, 1.5, 0.0, -0.5)


class DrawTests(unittest.TestCase):
    def test_seed_reproducibility(self):
        sample = list(mc.normal_draws(12, 42))
        self.assertEqual(len(sample), 12)
        self.assertEqual(sample, list(mc.normal_draws(12, 42)))
        self.assertNotEqual(sample, list(mc.normal_draws(12, 43)))

    def test_zero_uniform_is_redrawn(self):
        with patch.object(mc.random, 'Random') as rng:
            rng.return_value.random.side_effect = [0.0, 0.5, 0.975]
            z1, z2 = mc.normal_draws(2, 42)
        self.assertEqual(z1, 0.0)
        self.assertAlmostEqual(z2, 1.959964, places=6)

    def test_normal_sample(self):
        m = 100_000
        draws = list(mc.normal_draws(m, 42))
        self.assertEqual(len(draws), m)
        # Four sampling standard errors for a normal mean, variance and binomial share.
        self.assertAlmostEqual(statistics.mean(draws), 0, delta=4 / math.sqrt(m))
        self.assertAlmostEqual(statistics.variance(draws), 1, delta=4 * math.sqrt(2 / (m - 1)))
        below = sum(z < 1.96 for z in draws) / m
        self.assertAlmostEqual(below, 0.975, delta=4 * math.sqrt(0.975 * 0.025 / m))


class PricingTests(unittest.TestCase):
    def test_black_scholes_reference(self):
        self.assertAlmostEqual(mc.black_scholes_call(*CASE), 9.9251, delta=0.0001)

    def test_five_draw_trace(self):
        price, se = mc.price_call_mc(*CASE, iter(TRACE))
        self.assertAlmostEqual(price, 10.0849, delta=0.0001)
        self.assertAlmostEqual(se, 6.9217, delta=0.0001)

    def test_constant_draws(self):
        price, se = mc.price_call_mc(*CASE, [0.0] * 7)
        self.assertAlmostEqual(price, 1.9409, delta=0.0001)
        self.assertAlmostEqual(se, 0.0, delta=1e-12)

    def test_high_strike(self):
        self.assertEqual(mc.price_call_mc(100, 10**9, 0.04, 0.20, 1, TRACE), (0.0, 0.0))

    def test_too_few_draws(self):
        for draws in ([], [0.5]):
            with self.assertRaises(ValueError):
                mc.price_call_mc(*CASE, iter(draws))

    def test_nonpositive_parameters(self):
        for index in (0, 1, 3, 4):
            for value in (0, -1):
                args = list(CASE)
                args[index] = value
                with self.assertRaises(ValueError):
                    mc.price_call_mc(*args, TRACE)

    def test_seeded_price_reproducibility(self):
        first = mc.price_call_mc(*CASE, mc.normal_draws(100, 42))
        self.assertEqual(first, mc.price_call_mc(*CASE, mc.normal_draws(100, 42)))

    def test_interval_coverage(self):
        hits = 0
        for seed in range(1, 201):
            price, se = mc.price_call_mc(*CASE, mc.normal_draws(1_000, seed))
            hits += abs(price - 9.9251) <= 1.96 * se
        self.assertTrue(184 <= hits <= 196, f'{hits}/200 intervals covered 9.9251')
