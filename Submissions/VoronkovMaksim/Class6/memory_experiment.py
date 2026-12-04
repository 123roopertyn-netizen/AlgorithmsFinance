"""Optional Class 6 memory experiment. Run from Class6 with python -B memory_experiment.py."""
import json
import math
import subprocess
import sys
import time
import tracemalloc

from optimization.optimized import price_call_mc_fast
from price_call import normal_draws

M, SEED = 1_000_000, 42
CASE = (100, 100, 0.04, 0.20, 1)
LIMIT = 60
MIB = 2 ** 20


def measure(mode):
    tracemalloc.start(1)
    start = time.perf_counter()
    draws = normal_draws(M, SEED)
    if mode == 'stored':
        draws = list(draws)
    estimate, se = price_call_mc_fast(*CASE, draws)
    elapsed = time.perf_counter() - start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return dict(status='completed', peak_bytes=peak, peak_MiB=peak / MIB,
                traced_seconds=elapsed, estimate=estimate, standard_error=se)


def run():
    report = dict(python=sys.version.split()[0], paths=M, seed=SEED, S0=CASE[0],
                  K=CASE[1], r=CASE[2], sigma=CASE[3], T=CASE[4], timeout_seconds=LIMIT,
                  pricer='price_call_mc_fast', generator='normal_draws',
                  memory='Peak Python allocations traced from before draw generation through pricing.',
                  runtime='Single traced wall time for generation and pricing; excludes imports, process startup and output.',
                  space='Streaming holds RNG state, the current draw and a fixed number of accumulators (O(1)). The stored list holds all m draws (O(m)).')
    runs = report['configurations'] = {}
    for mode in ('streamed', 'stored'):
        try:
            child = subprocess.run([sys.executable, '-B', __file__, mode], timeout=LIMIT,
                                   capture_output=True, text=True, check=True)
            runs[mode] = json.loads(child.stdout)
        except subprocess.TimeoutExpired:
            runs[mode] = dict(status='timeout')
    a, b = runs.values()
    if a['status'] == b['status'] == 'completed':
        report['agreement_absolute_tolerance'] = 1e-12
        report['agree'] = all(math.isclose(a[k], b[k], rel_tol=0.0, abs_tol=1e-12)
                              for k in ('estimate', 'standard_error'))
        saved = b['peak_bytes'] - a['peak_bytes']
        report['streaming_savings'] = dict(bytes=saved, MiB=saved / MIB,
                                            percent_of_stored=100 * saved / b['peak_bytes'])
    print(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    if len(sys.argv) == 1:
        report = run()
        sys.exit(0 if report.get('agree') else 1)
    if sys.argv[1:] not in (['streamed'], ['stored']):
        sys.exit('Run without arguments for both configurations.')
    print(json.dumps(measure(sys.argv[1])))
