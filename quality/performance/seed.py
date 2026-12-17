"""Environment of QS-1: before each run, every test user has a folder qs1/ with exactly N files
(10 KB each) and an empty folder qs1-up/ for the uploads of the run.

    python3 -I quality/performance/seed.py            # N = 100 (the environment of QS-1)
    python3 -I quality/performance/seed.py 1000       # variation: more data
"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import N_USERS, USER_PASSWORD, request, user_name  # noqa: E402

N_FILES = int(sys.argv[1]) if len(sys.argv) > 1 else 100
CONTENT = b"x" * 10 * 1024


def seed_user(i):
    name = user_name(i)
    auth = (name, USER_PASSWORD)
    root = f"/remote.php/dav/files/{name}"
    for folder in ("qs1", "qs1-up"):
        request("DELETE", f"{root}/{folder}", auth)            # 204, or 404 on the first run
        status, _ = request("MKCOL", f"{root}/{folder}", auth)
        if status != 201:
            raise RuntimeError(f"{name}: MKCOL {folder} -> {status}")
    for n in range(1, N_FILES + 1):
        status, _ = request("PUT", f"{root}/qs1/file-{n:04d}.txt", auth, CONTENT)
        if status not in (201, 204):
            raise RuntimeError(f"{name}: PUT file-{n:04d} -> {status}")
    status, body = request("PROPFIND", f"{root}/qs1/", auth, headers={"Depth": "1"})
    entries = body.count(b"<d:response>") - 1                 # minus the folder itself
    if status != 207 or entries != N_FILES:
        raise RuntimeError(f"{name}: PROPFIND -> {status}, {entries} entries (expected {N_FILES})")
    return name


start = time.monotonic()
with ThreadPoolExecutor(max_workers=5) as pool:
    for name in pool.map(seed_user, range(1, N_USERS + 1)):
        pass
print(f"seeded {N_USERS} users x {N_FILES} files in {time.monotonic() - start:.0f} s")
