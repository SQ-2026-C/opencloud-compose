#!/bin/sh
# QS-1 variation on a public folder link: N repetitions, each with the environment reproduced first
# (Traefik restarted: empty rate-limit counters; a new public folder link with 100 files).
#   quality/performance/run_public.sh LABEL [VUS]
set -e
cd "$(dirname "$0")/../.."
LABEL=${1:-qs1-public}; VUS=${2:-3}
OUT=quality/results/$LABEL
mkdir -p "$OUT"; chmod 777 quality/results "$OUT"
for rep in $(seq 1 "${REPS:-3}"); do
  echo "== $LABEL, repetition $rep: VUS=$VUS"
  quality/dc restart traefik > /dev/null 2>&1
  until curl -sk -o /dev/null -w '%{http_code}' https://cloud.opencloud.localtest.me:4443/status.php | grep -q 200; do sleep 1; done
  python3 -I quality/performance/setup_public.py
  TOKEN=$(python3 -c 'import json;print(json.load(open("quality/results/qs1-public/link.json"))["token"])')
  quality/dc run --rm k6 run -q -e VUS="$VUS" -e TOKEN="$TOKEN" -e PASSWORD='Qs1-Public!2026' \
      --summary-export "/results/$LABEL/summary-$rep.json" /scripts/publiclink.js \
      > "$OUT/k6-$rep.txt" 2>&1 && echo "k6 exit 0 (thresholds met)" || echo "k6 exit $? (threshold crossed)"
  grep -E "^ +(✓|✗)|scenario:load|crossed" "$OUT/k6-$rep.txt" | grep -v "level=warning" || true
done
