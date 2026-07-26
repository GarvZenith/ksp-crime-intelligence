"""Security primitives — token signing and password hashing.

Implemented with the Python standard library only (hmac / hashlib), so the
service has no extra dependency to install on the deployment runtime and the
behaviour is fully auditable — important for a police system where third-party
crypto libraries would need separate review.

  - Tokens : compact JWT-style  header.payload.signature  (HMAC-SHA256)
  - Passwords: PBKDF2-HMAC-SHA256, 120k iterations, per-user random salt

Production note: when moving to Catalyst Authentication (KSP_AUTH_PROVIDER=
catalyst), token issuing/validation is handled by Catalyst and these helpers
are only used for the local/offline provider.
"""
from __future__ import annotations
from typing import Optional

import base64
import hashlib
import hmac
import json
import os
import secrets
import time

# Signing key. MUST be set in production (Catalyst env variable).
SECRET_KEY = os.getenv("KSP_SECRET_KEY", "dev-only-insecure-key-change-in-production")
TOKEN_TTL_SECONDS = int(os.getenv("KSP_TOKEN_TTL", str(8 * 60 * 60)))  # 8h shift

PBKDF2_ITERATIONS = 120_000


# --------------------------------------------------------------------------- #
# password hashing
# --------------------------------------------------------------------------- #
def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Returns 'salt$hash' — salt is generated when not supplied."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(),
                                 PBKDF2_ITERATIONS)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    # constant-time compare — timing attacks se bachne ke liye
    return hmac.compare_digest(hash_password(password, salt), stored)


# --------------------------------------------------------------------------- #
# tokens
# --------------------------------------------------------------------------- #
def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _b64d(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def _sign(msg: str) -> str:
    return _b64e(hmac.new(SECRET_KEY.encode(), msg.encode(), hashlib.sha256).digest())


def create_token(payload: dict, ttl: Optional[int] = None) -> str:
    body = {**payload, "iat": int(time.time()),
            "exp": int(time.time()) + (ttl or TOKEN_TTL_SECONDS)}
    header = _b64e(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    claims = _b64e(json.dumps(body, separators=(",", ":")).encode())
    msg = f"{header}.{claims}"
    return f"{msg}.{_sign(msg)}"


class TokenError(Exception):
    """Invalid, tampered, or expired token."""


def decode_token(token: str) -> dict:
    try:
        header, claims, signature = token.split(".")
    except ValueError as exc:
        raise TokenError("malformed token") from exc

    if not hmac.compare_digest(_sign(f"{header}.{claims}"), signature):
        raise TokenError("signature mismatch")

    try:
        payload = json.loads(_b64d(claims))
    except Exception as exc:  # noqa: BLE001
        raise TokenError("unreadable payload") from exc

    if payload.get("exp", 0) < time.time():
        raise TokenError("token expired")
    return payload
