"""Who may use this server.

The server listens on the network so phones can reach it, so every request must carry the access token, which
is created on first start and kept in data/config.json. A device gets the token once, by pairing:

* scanning the QR code on the computer (``/pair?t=<token>&a=<addresses>``), or
* typing the 6-digit code shown next to it (POST /api/pair), which is valid for 10 minutes and 5 attempts.

Browsers then keep it in a cookie; the Android app sets the same cookie natively. Requests from 127.0.0.1 are
NOT trusted on their own, because ``tailscale serve`` forwards phones' connections from 127.0.0.1 too.
Set PAPERSCROLL_AUTH=0 to switch the check off (sandbox tests only).
"""
from __future__ import annotations

import hmac
import os
import secrets
import threading
import time

from . import config

COOKIE = "ps_token"
HEADER = "x-paperscroll-token"
CODE_TTL = 600
CODE_TRIES = 5

# reachable without the token: pairing, the locked page and what it needs, the APK download, a liveness probe
PUBLIC_EXACT = {"/api/ping", "/api/pair", "/pair", "/pair.html", "/locked.html", "/icon.svg", "/icon-192.png",
                "/icon-512.png", "/apple-touch-icon.png", "/favicon.ico", "/style.css", "/manifest.webmanifest"}
PUBLIC_PREFIX = ("/download/", "/fonts/", "/vendor/")

_lock = threading.Lock()
_code: dict = {"code": None, "until": 0.0, "tries": 0}
_token: str | None = None


def enabled() -> bool:
    return os.environ.get("PAPERSCROLL_AUTH", "1") != "0"


def token() -> str:
    global _token
    if _token:
        return _token
    cfg = config.load()
    if not cfg.get("access_token"):
        cfg["access_token"] = secrets.token_urlsafe(24)
        config.save(cfg)
    _token = cfg["access_token"]
    return _token


def reset_token() -> str:
    """New token: every paired device has to pair again."""
    global _token
    cfg = config.load()
    cfg["access_token"] = _token = secrets.token_urlsafe(24)
    config.save(cfg)
    with _lock:
        _code.update(code=None, until=0.0, tries=0)
    return _token


def valid(t: str | None) -> bool:
    return bool(t) and hmac.compare_digest(t.encode(), token().encode())


def from_request(request) -> str | None:
    return (request.headers.get(HEADER) or request.cookies.get(COOKIE) or request.query_params.get("t") or None)


def public(path: str) -> bool:
    return path in PUBLIC_EXACT or path.startswith(PUBLIC_PREFIX)


def pair_code() -> dict:
    """The current 6-digit code (a new one when the old one expired or was guessed at too often)."""
    with _lock:
        now = time.time()
        if not _code["code"] or now > _code["until"] or _code["tries"] >= CODE_TRIES:
            _code.update(code=f"{secrets.randbelow(10**6):06d}", until=now + CODE_TTL, tries=0)
        return {"code": _code["code"], "expires_in": int(_code["until"] - now)}


def redeem(code: str) -> bool:
    with _lock:
        if not _code["code"] or time.time() > _code["until"] or _code["tries"] >= CODE_TRIES:
            return False
        if hmac.compare_digest(str(code).strip().encode(), _code["code"].encode()):
            _code.update(code=None, until=0.0, tries=0)   # one code, one device
            return True
        _code["tries"] += 1
        return False
