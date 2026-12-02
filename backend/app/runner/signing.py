"""Signs requests to Nm7's runner. The same scheme as runner/proxy/signing.py (the proxy checks it; a test makes sure
the two agree): headers X-Nm7-Ts, X-Nm7-Nonce and X-Nm7-Sig = hex HMAC-SHA256 with RUNNER_SECRET of
"v1\\n<METHOD>\\n<path>\\n<ts>\\n<nonce>\\n<sha256 hex of the body>". The proxy refuses it after 60 seconds or a second
time (replay)."""

import hashlib
import hmac
import secrets
import time


def message(method: str, path: str, ts: str, nonce: str, body: bytes) -> bytes:
    digest = hashlib.sha256(body or b"").hexdigest()
    return f"v1\n{method.upper()}\n{path}\n{ts}\n{nonce}\n{digest}".encode()


def sign(secret: str, method: str, path: str, body: bytes, ts: int | None = None, nonce: str | None = None) -> dict:
    ts_s = str(int(time.time() if ts is None else ts))
    nonce = nonce or secrets.token_hex(16)
    sig = hmac.new(secret.encode(), message(method, path, ts_s, nonce, body), hashlib.sha256).hexdigest()
    return {"X-Nm7-Ts": ts_s, "X-Nm7-Nonce": nonce, "X-Nm7-Sig": sig}
