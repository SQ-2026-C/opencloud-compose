"""Trade-off of the QS-1 tactic (cache of basic auth verifications): how long does a credential keep
working after it is revoked?

    python3 -I quality/performance/revocation.py LABEL [REPS]

For each repetition and each kind of revocation (password changed, account disabled), on a dedicated
user (revokeuser):
  1. the user authenticates with its password (a PROPFIND on its home), so that a cache, if any,
     holds the credential;
  2. the admin revokes it through the Libre Graph API (new password, or accountEnabled = false);
  3. the old credential is tried every 0.25 s until it is refused (401), for at most 120 s.
The measure is the time from the end of the revocation request to the first refusal.
Results: quality/results/<LABEL>/revocation.csv
"""
import csv
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import ADMIN, request  # noqa: E402

LABEL = sys.argv[1]
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
USER = "revokeuser"
PASSWORDS = ["Qs1-Revoke-Pass!2026", "Qs1-Revoke-Pass!2027"]
LIMIT_S = 120
JSON = {"Content-Type": "application/json"}


def graph(method, path, body=None):
    status, answer = request(method, "/graph/v1.0" + path, ADMIN,
                             json.dumps(body).encode() if body is not None else None, JSON)
    return status, (json.loads(answer) if answer and answer[:1] in b"{[" else answer)


def user_id():
    status, answer = graph("GET", f"/users/{USER}")
    if status == 200:
        return answer["id"]
    status, answer = graph("POST", "/users", {
        "onPremisesSamAccountName": USER, "displayName": "Revoke User", "mail": f"{USER}@example.org",
        "passwordProfile": {"password": PASSWORDS[0]}})
    assert status in (200, 201), (status, answer)
    return answer["id"]


def propfind(password):
    status, _ = request("PROPFIND", f"/remote.php/dav/files/{USER}/", (USER, password), headers={"Depth": "0"})
    return status


def wait_refused(password):
    start = time.monotonic()
    tries = 0
    while time.monotonic() - start < LIMIT_S:
        tries += 1
        if propfind(password) == 401:
            return round(time.monotonic() - start, 2), tries
        time.sleep(0.25)
    return None, tries


uid = user_id()
graph("PATCH", f"/users/{uid}", {"accountEnabled": True, "passwordProfile": {"password": PASSWORDS[0]}})
current = PASSWORDS[0]
out = f"quality/results/{LABEL}"
os.makedirs(out, exist_ok=True)
rows = []
for rep in range(1, REPS + 1):
    for kind in ("password-changed", "account-disabled"):
        assert propfind(current) == 207, "the user cannot authenticate before the revocation"
        if kind == "password-changed":
            new = PASSWORDS[1] if current == PASSWORDS[0] else PASSWORDS[0]
            status, answer = graph("PATCH", f"/users/{uid}", {"passwordProfile": {"password": new}})
        else:
            status, answer = graph("PATCH", f"/users/{uid}", {"accountEnabled": False})
        assert status in (200, 204), (status, answer)
        seconds, tries = wait_refused(current)
        new_ok = None
        if kind == "password-changed":
            current = new
            new_ok = propfind(current)
        else:
            graph("PATCH", f"/users/{uid}", {"accountEnabled": True})
            time.sleep(1)
        refused = f"{seconds} s" if seconds is not None else f"not refused after {LIMIT_S} s"
        print(f"rep {rep} {kind}: old credential refused after {refused} ({tries} tries)"
              + (f"; new password -> {new_ok}" if new_ok else ""))
        rows.append({"rep": rep, "kind": kind, "seconds_until_refused": seconds, "tries": tries,
                     "new_password_status": new_ok})
    # let a cache, if any, forget the last credential before the next repetition
    time.sleep(1)

with open(f"{out}/revocation.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
