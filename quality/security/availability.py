"""QS-2 variation (availability): while an attacker sends wrong passwords to link A with 10 connections
for DURATION seconds, a legitimate user opens an unrelated link B from another IP (container 'probe').

    python3 -I quality/security/availability.py LABEL         # run from the root of opencloud-compose
Requires: quality/security/setup_link.py has created link A (quality/results/qs2/link.json).
"""
import base64
import json
import os
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, "quality")
from common import ADMIN, BASE_URL, request  # noqa: E402

DURATION, WORKERS = 45, 10
label = sys.argv[1] if len(sys.argv) > 1 else "availability"

# link B: another file, another password, same owner
root = f"/remote.php/dav/files/{ADMIN[0]}"
request("DELETE", f"{root}/qs2-other", ADMIN)
request("MKCOL", f"{root}/qs2-other", ADMIN)
request("PUT", f"{root}/qs2-other/other.txt", ADMIN, b"another file, another link\n")
form = urllib.parse.urlencode({"path": "/qs2-other/other.txt", "shareType": 3, "permissions": 1,
                               "password": "Other-Link!2026"}).encode()
_, body = request("POST", "/ocs/v2.php/apps/files_sharing/api/v1/shares?format=json", ADMIN, form,
                  {"Content-Type": "application/x-www-form-urlencoded", "OCS-APIRequest": "true"})
token_b = json.loads(body)["ocs"]["data"]["token"]
link_a = json.load(open("quality/results/qs2/link.json"))

ctx = ssl._create_unverified_context()
counts, stop = {}, False


def attacker(worker):
    n = 0
    while not stop:
        auth = base64.b64encode(f"public:Guess{worker}-{n}!2026".encode()).decode()
        req = urllib.request.Request(f"{BASE_URL}/dav/public-files/{link_a['token']}/{link_a['file']}",
                                     headers={"public-token": link_a["token"], "Authorization": f"Basic {auth}"})
        try:
            status = urllib.request.urlopen(req, context=ctx, timeout=60).status
        except urllib.error.HTTPError as error:
            status = error.code
        counts[status] = counts.get(status, 0) + 1
        n += 1


threads = [threading.Thread(target=attacker, args=(w,)) for w in range(WORKERS)]
[t.start() for t in threads]
time.sleep(5)
probe = subprocess.run(["quality/dc", "run", "--rm", "-T", "probe", "python", "-I", "/quality/security/probe.py",
                        token_b, "Other-Link!2026", "other.txt", str(DURATION - 15)],
                       capture_output=True, text=True)
stop = True
[t.join() for t in threads]
lines = [f"attacker on link A: {WORKERS} connections, answers {dict(sorted(counts.items()))}",
         probe.stdout.strip().splitlines()[-1] if probe.stdout.strip() else f"probe failed: {probe.stderr[-300:]}"]
print("\n".join(lines))
os.makedirs(f"quality/results/qs2/{label}", exist_ok=True)
open(f"quality/results/qs2/{label}/availability.txt", "w").write("\n".join(lines) + "\n")
