"""A legitimate user of a public link, from its own IP (runs in the container 'probe' of quality/tools.yml).

    python -I /quality/security/probe.py TOKEN PASSWORD FILE [N]    # N accesses, one per second
"""
import base64
import os
import ssl
import statistics
import sys
import time
import urllib.error
import urllib.request

token, password, name = sys.argv[1:4]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 20
base = os.environ.get("BASE_URL", "https://cloud.opencloud.localtest.me:4443")
ctx = ssl._create_unverified_context()
auth = base64.b64encode(f"public:{password}".encode()).decode()
samples = []
for _ in range(n):
    req = urllib.request.Request(f"{base}/dav/public-files/{token}/{name}",
                                 headers={"public-token": token, "Authorization": f"Basic {auth}"})
    start = time.monotonic()
    try:
        status = urllib.request.urlopen(req, context=ctx, timeout=60).status
    except urllib.error.HTTPError as error:
        status = error.code
    samples.append((status, time.monotonic() - start))
    time.sleep(1)
secs = [s for _, s in samples]
print(f"legitimate user (own IP): {n} accesses, answers {sorted({str(c) for c, _ in samples})}, "
      f"median {statistics.median(secs):.3f} s, max {max(secs):.3f} s")
