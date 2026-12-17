"""Create the test users of QS-1 (once): loaduser01..loaduser20, through the Libre Graph API.

    python3 -I quality/setup/users.py

Idempotent: a user that already exists is reported and skipped. The first authenticated
request of each user (here, a PROPFIND on its home) makes the proxy create its personal space.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import ADMIN, N_USERS, USER_PASSWORD, request, user_name  # noqa: E402

failed = 0
for i in range(1, N_USERS + 1):
    name = user_name(i)
    body = json.dumps({
        "onPremisesSamAccountName": name,
        "displayName": f"Load User {i:02d}",
        "mail": f"{name}@example.org",
        "passwordProfile": {"password": USER_PASSWORD},
    }).encode()
    status, answer = request("POST", "/graph/v1.0/users", ADMIN, body,
                             {"Content-Type": "application/json"})
    if status in (200, 201):
        result = "created"
    elif status == 409 or b"already exists" in answer:
        result = "exists"
    else:
        result = f"ERROR {status} {answer[:200]!r}"
        failed += 1
    home, _ = request("PROPFIND", f"/remote.php/dav/files/{name}/", (name, USER_PASSWORD),
                      headers={"Depth": "0"})
    print(f"{name}: {result}; home PROPFIND -> {home}")
    failed += home != 207

sys.exit(1 if failed else 0)
