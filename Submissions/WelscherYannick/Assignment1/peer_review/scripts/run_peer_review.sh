#!/bin/sh
# Peer review of Version B in three Assignment 1 submissions (see ../README.md).
#
# Usage, from anywhere inside the course repository:
#   sh Submissions/WelscherYannick/Assignment1/peer_review/scripts/run_peer_review.sh [OUT_DIR]
# OUT_DIR defaults to peer_review/results_rerun/ (git-ignored), so the committed results/ stay
# unchanged. Optional: DATA_DIR=<folder with generated inputs> skips input generation.
#
# The three submission folders are copied to a temporary directory first; nothing inside
# Submissions/ is written to. All steps run strictly one after another, never in parallel.
# Python 3.11+ standard library only. About 10 minutes on an Apple M4 Pro.
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd -P)       # .../Submissions/WelscherYannick/Assignment1/peer_review
SUB=$(cd "$HERE/../../.." && pwd -P)            # .../Submissions
OUT=${1:-$HERE/results_rerun}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd -P)
WORK=$(cd "$(mktemp -d)" && pwd -P)
LOG=$OUT/run_log.txt
: >"$LOG"

step() {  # step <label> <command...>: run in the current directory, log rc and duration
  label=$1; shift
  echo "=== $(date '+%F %T') START $label: $*" >>"$LOG"
  t0=$(date +%s)
  "$@" >>"$LOG" 2>&1
  rc=$?
  echo "=== $(date '+%F %T') END $label rc=$rc after $(( $(date +%s) - t0 )) s" >>"$LOG"
  echo "$label rc=$rc"
}

echo "python: $(python3 --version 2>&1)" >>"$LOG"
echo "copies: <work>/welscher <work>/garv <work>/huize (from $(basename "$SUB")/)" >>"$LOG"

# ---- 0. temporary copies of the three submissions (code is never edited) ----
cp -R "$SUB/WelscherYannick/Assignment1" "$WORK/welscher" && rm -rf "$WORK/welscher/peer_review"
cp -R "$SUB/SharmaGarv/Assignment1" "$WORK/garv"
cp -R "$SUB/PengHuize/Assignment1" "$WORK/huize"
# Garv's README: "To rerun, use a fresh copy or move results/ aside first".
mv "$WORK/garv/results" "$WORK/garv/results_submitted"

# ---- 1. shared inputs: generated once with the course generator (identical in all three) ----
if [ -n "${DATA_DIR:-}" ]; then
  D=$(cd "$DATA_DIR" && pwd)
  echo "inputs: reused from DATA_DIR" >>"$LOG"
else
  cd "$WORK/welscher" && step inputs python3 bench/make_data.py
  D=$WORK/welscher/data/generated
fi
shasum -a 256 "$WORK/welscher/generate_orders.py" "$WORK/garv/generate_orders.py" "$WORK/huize/generate_orders.py" \
  | sed "s#$WORK#<work>#" >>"$LOG"

# ---- 2. each submission's own tests and own benchmark code, Version B only ----
cd "$WORK/welscher"
python3 -m unittest discover -s tests -t . >"$OUT/tests_welscher.txt" 2>&1
echo "welscher tests rc=$?" >>"$LOG"
step welscher_own python3 "$HERE/scripts/own_welscher_b.py" "$WORK/welscher" "$OUT/own_welscher_B.json"

cd "$WORK/garv"
python3 -B -m unittest discover -s tests -v >"$OUT/tests_garv.txt" 2>&1
echo "garv tests rc=$?" >>"$LOG"
step garv_own python3 -B "$HERE/scripts/own_garv_b.py" "$WORK/garv" "$D"
cp results/raw.jsonl "$OUT/own_garv_B_raw.jsonl"
cp results/summary.json "$OUT/own_garv_B_summary.json"

cd "$WORK/huize"
python3 -m scripts.check_correctness --output results_b/correctness.json >"$OUT/tests_huize.txt" 2>&1
echo "huize tests rc=$?" >>"$LOG"
step huize_own python3 -m scripts.benchmark --versions B --event-counts 1000 10000 100000 --seeds 42 43 44 \
  --repeats 5 --time-limit 3 --output results_b/full_results.csv --metadata results_b/full_environment.json
step huize_latency_detail python3 -m scripts.benchmark_latency_detail --events 10000 --seed 42 \
  --scenarios mixed buildup --versions B --output results_b/latency_detail.csv
cp results_b/full_results.csv "$OUT/own_huize_B_full_results.csv"
cp results_b/latency_detail.csv "$OUT/own_huize_B_latency_detail.csv"
cp results_b/full_environment.json "$OUT/own_huize_B_environment.json"
cp results_b/correctness.json "$OUT/own_huize_B_correctness.json"

# ---- 3. same harness for all three engines, one fresh process each, in this order ----
cd "$HERE"
for e in welscher garv huize; do
  step "same_harness_$e" python3 -I "$HERE/scripts/neutral_b.py" "$e" "$WORK/$e" "$D" "$OUT/same_harness_$e.json"
done

# ---- 4. tables and machine-readable summary from the saved files only ----
step compare python3 -I "$HERE/scripts/compare.py" "$OUT"

# ---- 5. replace local paths, remove the temporary copies ----
python3 -I - "$OUT" "$WORK" "$HERE" "$HOME" <<'EOF'
import sys
from pathlib import Path
out, work, here, home = sys.argv[1:]
for p in Path(out).iterdir():
    if p.suffix in (".txt", ".json", ".jsonl", ".csv", ".md"):
        t = p.read_text(encoding="utf-8")
        t2 = t.replace(work, "<work>").replace(here, "<peer_review>").replace(home, "<home>")
        if t2 != t:
            p.write_text(t2, encoding="utf-8")
EOF
rm -rf "$WORK"
echo "=== $(date '+%F %T') ALL DONE" >>"$LOG"
echo "done: $OUT"
