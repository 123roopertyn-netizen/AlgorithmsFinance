"""Grid and seed-42 accuracy experiment for the Class 6 call."""
import csv
import sys
from math import log, sqrt
from pathlib import Path
from statistics import linear_regression
from time import perf_counter

from price_call import grid_draws, normal_draws, price_call_mc, price_call_mc_welford

CASE = (100, 100, 0.04, 0.20, 1)
REFERENCE = 9.9251
SIZES = (10, 100, 1_000, 10_000, 100_000)
FIELDS = ('version', 'm', 'seed', 'repeat', 'phase', 'seconds', 'estimate',
          'standard_error', 'absolute_error')


def grid_experiment(writer):
    for version in ('welford', 'grid'):
        errors = []
        seed = 42 if version == 'welford' else None
        for m in SIZES:
            start = perf_counter()
            draws = normal_draws(m, seed) if version == 'welford' else grid_draws(m)
            estimate, se = price_call_mc_welford(*CASE, draws)
            seconds = perf_counter() - start
            error = abs(estimate - REFERENCE)
            writer.writerow((version, m, seed, 1, 'accuracy_total', seconds, estimate, se, error))
            errors.append(error)
        slope = linear_regression(list(map(log, SIZES)), list(map(log, errors))).slope
        print(f'{version}: fitted log-log error slope {slope:.4f}')


def runtime_experiment(writer):
    pricers = (('sums', price_call_mc), ('welford', price_call_mc_welford))
    for m in (1_000, 10_000, 100_000, 1_000_000):
        for repeat in range(4):  # Repeat zero warms both versions at this size.
            for version, price in (pricers if repeat % 2 else reversed(pricers)):
                start = perf_counter()
                draws = list(normal_draws(m, 42))
                ready = perf_counter()
                estimate, se = price(*CASE, draws)
                end = perf_counter()
                del draws
                if repeat:
                    writer.writerow((version, m, 42, repeat, 'generation', ready - start,
                                     '', '', '', ''))
                    for phase, seconds in (('estimation', end - ready), ('total', end - start)):
                        writer.writerow((version, m, 42, repeat, phase, seconds,
                                         estimate, se, abs(estimate - REFERENCE), sqrt(m) * se))


def save_runtime():
    folder = Path(__file__).parent
    with (folder / 'grid_accuracy.csv').open(newline='', encoding='utf-8') as grid:
        rows = list(csv.DictReader(grid))
    with (folder / 'results.csv').open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out)
        writer.writerow((*FIELDS, 'sqrt_m_times_se'))
        for row in rows:
            writer.writerow([row[key] for key in FIELDS] +
                            [sqrt(int(row['m'])) * float(row['standard_error'])])
        runtime_experiment(writer)


if __name__ == '__main__':
    if sys.argv[1:] == ['runtime']:
        save_runtime()
    elif not sys.argv[1:]:
        with Path(__file__).with_name('grid_accuracy.csv').open('w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(FIELDS)
            grid_experiment(writer)
    else:
        sys.exit('Usage: python benchmark.py [runtime]')
