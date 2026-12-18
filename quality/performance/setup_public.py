"""Environment of the QS-1 variation on public links: a folder qs1-public/ of the admin with exactly
100 files (10 KB), shared by a password-protected public link (role Viewer).

    python3 -I quality/performance/setup_public.py     # token saved in quality/results/qs1-public/link.json
"""
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import ADMIN, request  # noqa: E402

PASSWORD = "Qs1-Public!2026"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "qs1-public")
root = f"/remote.php/dav/files/{ADMIN[0]}/qs1-public"
request("DELETE", root, ADMIN)
assert request("MKCOL", root, ADMIN)[0] == 201
for n in range(1, 101):
    assert request("PUT", f"{root}/file-{n:04d}.txt", ADMIN, b"x" * 10 * 1024)[0] in (201, 204)
form = urllib.parse.urlencode({"path": "/qs1-public", "shareType": 3, "permissions": 1,
                               "password": PASSWORD, "name": "QS-1 public"}).encode()
status, body = request("POST", "/ocs/v2.php/apps/files_sharing/api/v1/shares?format=json", ADMIN, form,
                       {"Content-Type": "application/x-www-form-urlencoded", "OCS-APIRequest": "true"})
if status != 200:
    sys.exit(f"cannot create the public link: {status} {body[:300]!r}")
token = json.loads(body)["ocs"]["data"]["token"]
os.makedirs(OUT, exist_ok=True)
json.dump({"token": token, "password": PASSWORD}, open(os.path.join(OUT, "link.json"), "w"))
print(f"public folder link: token={token}")
