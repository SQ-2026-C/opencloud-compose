#!/bin/sh
# QS-2: N repetitions; each one reproduces the environment first:
#   - Traefik is restarted, so that the counters of the rate limiter (in memory) start empty;
#   - a new public link is created.
#   quality/security/run.sh                 # 3 repetitions, sequential attacker
#   REPS=1 WORKERS=10 quality/security/run.sh workers-10
set -e
cd "$(dirname "$0")/../.."
PREFIX=${1:-run}
for rep in $(seq 1 "${REPS:-3}"); do
  echo "== QS-2 $PREFIX, repetition $rep (WORKERS=${WORKERS:-1})"
  quality/dc restart traefik > /dev/null 2>&1
  until curl -sk -o /dev/null -w '%{http_code}' https://cloud.opencloud.localtest.me:4443/status.php | grep -q 200; do sleep 1; done
  python3 -I quality/security/setup_link.py
  LABEL="$PREFIX-$rep" python3 -I quality/security/bruteforce.py && echo "exit 0" || echo "exit $?"
done
