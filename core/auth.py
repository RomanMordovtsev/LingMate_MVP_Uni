"""Login + per-user data (roadmap C.8 slice a).

Off by default: local use and tests stay single-user without a password. On a hosted
instance set ``LINGMATE_AUTH=1`` and a long random ``LINGMATE_SECRET_KEY``; then every
``/api/*`` call (except status and auth) needs a session cookie, and any ``user_id`` the
client sends (path, query or JSON body) must be the logged-in account's own.

Stdlib only: scrypt password hashes, HMAC-signed session tokens (no server-side
session table, so logout clears the cookie; a stolen token is valid until it expires).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import secrets
import time
import unicodedata

COOKIE_NAME = "lm_session"
SESSION_DAYS = 30
MIN_PASSWORD = 8
MAX_FAILURES = 5            # failed logins per email before a pause
LOCK_SECONDS = 15 * 60

_SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1}
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_RUNTIME_SECRET = secrets.token_hex(32)


def enabled() -> bool:
    return os.getenv("LINGMATE_AUTH", "").strip().lower() in {"1", "true", "yes", "on"}


def secret_key() -> str:
    """LINGMATE_SECRET_KEY; without it a per-process key (sessions end on restart)."""
    return os.getenv("LINGMATE_SECRET_KEY") or _RUNTIME_SECRET


def signup_code() -> str:
    return os.getenv("LINGMATE_SIGNUP_CODE", "")


# --- passwords -------------------------------------------------------------
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, dklen=32, **_SCRYPT)
    return "scrypt${}${}${}${}${}".format(_SCRYPT["n"], _SCRYPT["r"], _SCRYPT["p"],
                                         salt.hex(), digest.hex())


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt, digest = stored.split("$")
        if algo != "scrypt":
            return False
        got = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt), dklen=32,
                             n=int(n), r=int(r), p=int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(got.hex(), digest)


# --- emails and user ids ---------------------------------------------------
def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email)) and len(email) <= 254


def user_id_from_email(email: str) -> str:
    """Readable data key from the address: 'Roman.M@x.es' → 'roman-m'."""
    local = unicodedata.normalize("NFKD", email.split("@")[0]).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", local.lower()).strip("-")[:32]
    return slug or "user"


def unique_user_id(base: str, taken) -> str:
    """`taken(user_id) -> bool`; adds -2, -3 … until free."""
    candidate, n = base, 2
    while taken(candidate):
        candidate, n = f"{base}-{n}", n + 1
    return candidate


# --- session tokens --------------------------------------------------------
def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:
    return _b64(hmac.new(secret_key().encode(), payload.encode(), hashlib.sha256).digest())


def make_token(user_id: str, now: float | None = None) -> str:
    expires = int((now if now is not None else time.time()) + SESSION_DAYS * 86400)
    payload = f"{_b64(user_id.encode())}.{expires}"
    return f"{payload}.{_sign(payload)}"


def read_token(token: str | None, now: float | None = None) -> str | None:
    """The user id of a valid, unexpired token, else None."""
    try:
        uid_b64, expires, sig = (token or "").split(".")
        payload = f"{uid_b64}.{expires}"
        if not hmac.compare_digest(sig, _sign(payload)):
            return None
        if int(expires) < (now if now is not None else time.time()):
            return None
        return _unb64(uid_b64).decode()
    except (ValueError, UnicodeDecodeError):
        return None


# --- brute-force pause (in memory: enough for one small instance) -----------
class LoginThrottle:
    def __init__(self) -> None:
        self._fails: dict[str, list[float]] = {}

    def locked(self, key: str, now: float | None = None) -> bool:
        now = now if now is not None else time.time()
        recent = [t for t in self._fails.get(key, []) if now - t < LOCK_SECONDS]
        self._fails[key] = recent
        return len(recent) >= MAX_FAILURES

    def fail(self, key: str, now: float | None = None) -> None:
        self._fails.setdefault(key, []).append(now if now is not None else time.time())

    def clear(self, key: str) -> None:
        self._fails.pop(key, None)


def check_owner(session_user: str, request_user_ids: list[str]) -> bool:
    """Every user id the request names must be the session's own."""
    return all(uid == session_user for uid in request_user_ids if uid)
