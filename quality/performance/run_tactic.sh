#!/bin/sh
# Re-verification of the QS-1 tactic (cache of basic auth verifications), and of the other scenario.
# Needs the server branch entrega-4/qs1-auth-cache built into the image (quality/dc build opencloud).
#   1. before (PROXY_BASIC_AUTH_CACHE_TTL=0, same image): the failing variation of QS-1 (50 users,
#      3 repetitions) and the revocation time of a credential;
#   2. after (TTL 60 s): the same variation, QS-1 itself, the limit-seeking points 100 and 200,
#      QS-2 (3 runs), and the revocation time.
#   quality/performance/run_tactic.sh
set -e
cd "$(dirname "$0")/../.."

deploy() {   # $1 = TTL of the cache
  PROXY_BASIC_AUTH_CACHE_TTL=$1 quality/dc up -d >/dev/null 2>&1
  sleep 10
  until curl -sk -o /dev/null -w '%{http_code}' https://cloud.opencloud.localtest.me:4443/status.php | grep -q 200; do sleep 2; done
  echo "== deployed with PROXY_BASIC_AUTH_CACHE_TTL=$1: $(docker exec opencloud-opencloud-1 printenv PROXY_BASIC_AUTH_CACHE_TTL)"
  python3 -I quality/setup/users.py >/dev/null    # first request of each user after the restart
}

deploy 0
quality/performance/run.sh 50 60s 100 qs1-v50-before
python3 -I quality/performance/revocation.py qs1-revocation-before

deploy 60s
quality/performance/run.sh 50 60s 100 qs1-v50-tactic
quality/performance/run.sh 20 60s 100 qs1-auth-cache
REPS=1 quality/performance/run.sh 100 30s 100 limit-100-tactic
REPS=1 quality/performance/run.sh 200 30s 100 limit-200-tactic
for rep in 1 2 3; do
  echo "== QS-2 with the QS-1 tactic, run $rep"
  python3 -I quality/security/setup_link.py
  LABEL=qs1-tactic-$rep python3 -I quality/security/bruteforce.py || true
done
python3 -I quality/performance/revocation.py qs1-revocation-tactic
