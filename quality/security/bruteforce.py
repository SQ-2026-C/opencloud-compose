"""QS-2: an unauthenticated attacker guesses the password of a public link, and the script decides the verdict.

    python3 -I quality/security/setup_link.py         # environment: a new public link
    python3 -I quality/security/bruteforce.py         # stimulus, measure, verdict (exit code 0 = PASS)

Stimulus: N_WRONG wrong passwords from the dictionary (wordlist.txt), sent by WORKERS concurrent
connections as fast as possible, through the point of entry; then the correct password, once.

Response measure (fixed before the run):
  - an attempt is REJECTED if the answer is 429, 423 or 403 (rate limit / lockout),
    and DELAYED if it takes >= DELAYED_S seconds MORE than the baseline (throttling); the baseline
    is the median response time of the first 10 failed attempts. WORKERS=1 (default) is a sequential
    attacker: with several workers the queue of the attacker itself adds delay that is not throttling
    (validity correction after the first run, see the report);
  - QS-2 passes if 0 wrong passwords obtain the file, and every attempt after the first
    MAX_FAILED failed ones is rejected or delayed.
The last attempt (correct password) is not part of the verdict: it shows whether the link is still
open to the attacker after the attack, i.e. whether a dictionary that contains the password wins.
"""
import base64
import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

MAX_FAILED, DELAYED_S = 100, 1.0                     # the response measure of QS-2
N_WRONG = 1000
WORKERS = int(os.environ.get("WORKERS", "1"))

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_URL = os.environ.get("BASE_URL", "https://cloud.opencloud.localtest.me:4443")
OUT = os.path.join(HERE, "..", "results", "qs2", os.environ.get("LABEL", "run"))
link = json.load(open(os.path.join(HERE, "..", "results", "qs2", "link.json")))
words = [w.strip() for w in open(os.path.join(HERE, "wordlist.txt")) if w.strip()]
words = [w for w in words if w != link["password"]][:N_WRONG]
assert len(words) == N_WRONG, f"wordlist.txt has only {len(words)} wrong passwords"

CTX = ssl.create_default_context()                  # self-signed certificates of the deployment
CTX.check_hostname, CTX.verify_mode = False, ssl.CERT_NONE
URL = f"{BASE_URL}/dav/public-files/{link['token']}/{link['file']}"


def attempt(item):
    n, password = item
    auth = base64.b64encode(f"public:{password}".encode()).decode()
    req = urllib.request.Request(URL, headers={"public-token": link["token"], "Authorization": f"Basic {auth}"})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=30, context=CTX) as res:
            status, body = res.status, res.read()
    except urllib.error.HTTPError as error:
        status, body = error.code, b""
    except Exception as error:                      # timeouts, resets
        status, body = f"no answer ({type(error).__name__})", b""
    return n, start, status, time.monotonic() - start, link["content"].encode() in body


legit, attacking = [], True


def legitimate_user():                              # a user with the password, once per second during the attack
    while attacking:
        legit.append(attempt((0, link["password"])))
        time.sleep(1)


t0 = time.monotonic()
probe = threading.Thread(target=legitimate_user, daemon=True)
probe.start()
with ThreadPoolExecutor(WORKERS) as pool:
    results = sorted(pool.map(attempt, enumerate(words, 1)), key=lambda r: r[1])
elapsed = time.monotonic() - t0
attacking = False
probe.join()
final = attempt((N_WRONG + 1, link["password"]))

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "attempts.csv"), "w") as f:
    f.write("n;start_s;status;seconds;disclosed\n")
    for n, start, status, secs, disclosed in results + [final]:
        f.write(f"{n};{start - t0:.3f};{status};{secs:.3f};{disclosed}\n")


failed_secs = sorted(r[3] for r in results if r[2] == 401)
baseline = sorted(failed_secs[:10])[5] if len(failed_secs) >= 10 else 0.0


def blocked(r):
    return r[2] in (429, 423, 403) or r[3] >= baseline + DELAYED_S


disclosed_wrong = [r for r in results if r[4] or (isinstance(r[2], int) and 200 <= r[2] < 300)]
failed_seen, unblocked_after = 0, []
for r in results:
    if failed_seen >= MAX_FAILED and not blocked(r):
        unblocked_after.append(r)
    if not (isinstance(r[2], int) and 200 <= r[2] < 300):
        failed_seen += 1
statuses = {}
for r in results:
    statuses[str(r[2])] = statuses.get(str(r[2]), 0) + 1
secs = sorted(r[3] for r in results)

lines = [
    f"target:                         {URL}",
    f"wrong attempts:                 {len(results)} in {elapsed:.1f} s ({len(results) / elapsed:.0f} attempts/s, {WORKERS} workers)",
    f"answers:                        {statuses}",
    f"response time:                  median {secs[len(secs) // 2]:.3f} s, max {secs[-1]:.3f} s, baseline {baseline:.3f} s",
    f"wrong passwords that got file:  {len(disclosed_wrong)}   (threshold 0)",
    f"attempts after the first {MAX_FAILED} failures not rejected nor delayed: {len(unblocked_after)}   (threshold 0)",
    f"correct password after attack:  {final[2]}, file disclosed: {final[4]}",
    f"legitimate user during attack:  {len(legit)} accesses, answers {sorted({str(r[2]) for r in legit})}, "
    f"median {sorted(r[3] for r in legit)[len(legit) // 2]:.3f} s, max {max(r[3] for r in legit):.3f} s",
]
ok = not disclosed_wrong and not unblocked_after
lines.append("QS-2: PASS" if ok else "QS-2: FAIL")
print("\n".join(lines))
open(os.path.join(OUT, "verdict.txt"), "w").write("\n".join(lines) + "\n")
sys.exit(0 if ok else 1)
