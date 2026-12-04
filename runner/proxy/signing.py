"""Request signing shared by nm7-api (the sender) and the runner's proxy (the checker). Standard library only, so the
proxy image needs no packages.

Every request to the runner carries three headers:

  X-Nm7-Ts     the Unix time in seconds when nm7-api signed it
  X-Nm7-Nonce  32 random hex characters, never used twice
  X-Nm7-Sig    hex HMAC-SHA256, keyed with RUNNER_SECRET, of
               "v1\\n<METHOD>\\n<path>\\n<ts>\\n<nonce>\\n<sha256 hex of the body>"

The proxy refuses a request when a header is missing, the time is more than MAX_SKEW seconds away from its clock (both
ways), the nonce was already seen inside that window (a replay), or the signature doesn't match (a changed body, path
or method, or a different secret). backend/app/runner/signing.py is the same code on the nm7-api side; a test checks
that the two agree.
"""

import hashlib
import hmac
import secrets
import threading
import time

MAX_SKEW = 60  # seconds a signed request stays valid
NONCE_LEN = 32
HEADERS = ("x-nm7-ts", "x-nm7-nonce", "x-nm7-sig")


def message(method: str, path: str, ts: str, nonce: str, body: bytes) -> bytes:
    digest = hashlib.sha256(body or b"").hexdigest()
    return f"v1\n{method.upper()}\n{path}\n{ts}\n{nonce}\n{digest}".encode()


def signature(secret: str, method: str, path: str, ts: str, nonce: str, body: bytes) -> str:
    return hmac.new(secret.encode(), message(method, path, ts, nonce, body), hashlib.sha256).hexdigest()


def sign(secret: str, method: str, path: str, body: bytes, ts: int | None = None, nonce: str | None = None) -> dict:
    ts_s = str(int(time.time() if ts is None else ts))
    nonce = nonce or secrets.token_hex(NONCE_LEN // 2)
    return {
        "X-Nm7-Ts": ts_s,
        "X-Nm7-Nonce": nonce,
        "X-Nm7-Sig": signature(secret, method, path, ts_s, nonce, body),
    }


class Nonces:
    """Nonces seen in the last MAX_SKEW * 2 seconds (thread safe, bounded: the oldest are dropped first)."""

    def __init__(self, limit: int = 100_000):
        self.limit = limit
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def use(self, nonce: str, at: float) -> bool:
        """True the first time a nonce is seen; False for a replay."""
        with self._lock:
            if len(self._seen) >= self.limit or len(self._seen) % 1000 == 0:
                cutoff = at - MAX_SKEW * 2
                self._seen = {n: t for n, t in self._seen.items() if t > cutoff}
                while len(self._seen) >= self.limit:  # still full: forget the oldest
                    self._seen.pop(next(iter(self._seen)))
            if nonce in self._seen:
                return False
            self._seen[nonce] = at
            return True


def verify(
    secret: str, method: str, path: str, headers: dict, body: bytes, nonces: Nonces, at: float | None = None
) -> str:
    """An empty string when the request is genuine, else the reason it was refused (never echoes the secret)."""
    if not secret:
        return "not_configured"
    h = {k.lower(): v for k, v in headers.items()}
    ts, nonce, sig = (h.get(k) or "" for k in HEADERS)
    if not (ts and nonce and sig):
        return "unsigned"
    if not ts.isdigit() or len(nonce) != NONCE_LEN or not all(c in "0123456789abcdef" for c in nonce):
        return "bad_headers"
    at = time.time() if at is None else at
    if abs(at - int(ts)) > MAX_SKEW:
        return "expired"
    if not hmac.compare_digest(signature(secret, method, path, ts, nonce, body), sig.lower()):
        return "bad_signature"
    if not nonces.use(nonce, at):  # checked last: a forged request can't burn a real nonce
        return "replayed"
    return ""
