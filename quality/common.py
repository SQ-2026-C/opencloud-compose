"""Shared settings of the quality scripts: point of entry, credentials, test users."""
import base64
import os
import ssl
import urllib.error
import urllib.request

BASE_URL = os.environ.get("BASE_URL", "https://cloud.opencloud.localtest.me:4443")
ADMIN = ("admin", os.environ.get("ADMIN_PASSWORD", "admin"))

N_USERS = 20
USER_PASSWORD = "Qs1-Load-Pass!2026"          # satisfies the default password policy


def user_name(i):
    return f"loaduser{i:02d}"


# The deployment uses self-signed certificates (INSECURE=true in .env).
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


def request(method, path, auth, body=None, headers=None, timeout=60):
    """Send a request to the point of entry; return (status, body). HTTP errors are returned, not raised."""
    token = base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
    req = urllib.request.Request(BASE_URL + path, data=body, method=method,
                                 headers={"Authorization": f"Basic {token}", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
