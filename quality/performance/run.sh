#!/bin/sh
# QS-1: three repetitions, each with the environment reproduced before it (seed), and the
# resource usage of the containers sampled during the run (for the diagnosis).
#   quality/performance/run.sh                 # QS-1: 20 users, 60 s, 100 files
#   quality/performance/run.sh 100 30s 100 v100   # VUS DURATION FILES LABEL (variations)
set -e
cd "$(dirname "$0")/../.."
VUS=${1:-20}; DURATION=${2:-60s}; FILES=${3:-100}; LABEL=${4:-qs1}
OUT=quality/results/$LABEL
mkdir -p "$OUT"; chmod 777 quality/results "$OUT"

for rep in $(seq 1 "${REPS:-3}"); do
  echo "== $LABEL, repetition $rep: VUS=$VUS DURATION=$DURATION FILES=$FILES"
  python3 -I quality/performance/seed.py "$FILES"
  sleep 5                                              # let postprocessing of the seed settle
  ( while true; do docker stats --no-stream --format '{{.Name}};{{.CPUPerc}};{{.MemUsage}}' \
      | sed "s/^/$(date +%s);/"; done ) > "$OUT/stats-$rep.csv" 2>/dev/null &
  STATS=$!
  quality/dc run --rm k6 run -q -e VUS="$VUS" -e DURATION="$DURATION" \
      --summary-export "/results/$LABEL/summary-$rep.json" /scripts/load.js \
      > "$OUT/k6-$rep.txt" 2>&1 && echo "k6 exit 0 (thresholds met)" || echo "k6 exit $? (threshold crossed)"
  kill $STATS
  grep -E "^ +(✓|✗)|http_req|iterations|crossed" "$OUT/k6-$rep.txt" || true
done
