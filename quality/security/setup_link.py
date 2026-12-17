"""Environment of QS-2: a file shared by a public link with role Viewer and a password.

    python3 -I quality/security/setup_link.py         # prints the token; saved in quality/results/qs2/link.json

Reproducible: the folder qs2/ of the owner is deleted and recreated before each run, so every run
starts with a new link that has never received a failed attempt.
"""
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import ADMIN, request  # noqa: E402

OWNER = ADMIN                                   # the owner of the shared file
LINK_PASSWORD = "Qs2-Secret!2026"               # satisfies the default password policy
SECRET = b"QS-2 confidential content: this text must never be disclosed without the password.\n"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "qs2")

root = f"/remote.php/dav/files/{OWNER[0]}"
request("DELETE", f"{root}/qs2", OWNER)
assert request("MKCOL", f"{root}/qs2", OWNER)[0] == 201
assert request("PUT", f"{root}/qs2/secret.txt", OWNER, SECRET)[0] in (201, 204)

form = urllib.parse.urlencode({"path": "/qs2/secret.txt", "shareType": 3, "permissions": 1,
                               "password": LINK_PASSWORD, "name": "QS-2"}).encode()
status, body = request("POST", "/ocs/v2.php/apps/files_sharing/api/v1/shares?format=json", OWNER, form,
                       {"Content-Type": "application/x-www-form-urlencoded", "OCS-APIRequest": "true"})
if status != 200:
    sys.exit(f"cannot create the public link: {status} {body[:300]!r}")
data = json.loads(body)["ocs"]["data"]
link = {"token": data["token"], "url": data.get("url"), "password": LINK_PASSWORD, "file": "secret.txt",
        "content": SECRET.decode()}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "link.json"), "w") as f:
    json.dump(link, f, indent=2)
print(f"public link created: token={link['token']} url={link['url']}")
