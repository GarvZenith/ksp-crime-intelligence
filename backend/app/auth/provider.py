"""Authentication provider abstraction.

  KSP_AUTH_PROVIDER=local     -> self-hosted accounts (users table + HMAC tokens)
                                 Works fully offline. Used for local dev & demo.
  KSP_AUTH_PROVIDER=catalyst  -> Catalyst Authentication (required Catalyst
                                 service #17). The frontend signs in through the
                                 Catalyst Web SDK; this backend verifies the
                                 session and maps the Catalyst user to a local
                                 police profile (role, district, station).

Same pattern as the LLM provider: swapping providers is an env change, never a
code change, and a Catalyst failure degrades to a clear 401 rather than a crash.
"""
from __future__ import annotations
from typing import Optional

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import TokenError, create_token, decode_token, verify_password
from app.models.entities import User

AUTH_PROVIDER = os.getenv("KSP_AUTH_PROVIDER", "local")


@dataclass
class Principal:
    """The authenticated caller, independent of which provider verified them."""
    user_id: Optional[int]
    username: str
    full_name: str
    role: str
    district_id: Optional[int]
    station_id: Optional[int]

    @property
    def is_state_level(self) -> bool:
        return self.role == "SCRB_ADMIN"


class AuthError(Exception):
    """Authentication failed."""


class AuthProvider(ABC):
    @abstractmethod
    def authenticate(self, db: Session, credential: str) -> Principal:
        """Verify a bearer credential and return the Principal."""


class LocalAuthProvider(AuthProvider):
    """Self-hosted accounts — username/password issue an HMAC-signed token."""

    def login(self, db: Session, username: str, password: str) -> tuple[str, Principal]:
        user = db.scalar(select(User).where(User.username == username))
        if not user or not user.is_active or not verify_password(password, user.password_hash):
            # deliberately identical message — user enumeration se bachne ke liye
            raise AuthError("Invalid username or password")
        token = create_token({
            "sub": user.username, "uid": user.id, "role": user.role,
            "did": user.district_id, "sid": user.station_id,
        })
        return token, _principal_from_user(user)

    def authenticate(self, db: Session, credential: str) -> Principal:
        try:
            payload = decode_token(credential)
        except TokenError as exc:
            raise AuthError(str(exc)) from exc
        user = db.get(User, payload.get("uid"))
        if not user or not user.is_active:
            raise AuthError("Account disabled or not found")
        return _principal_from_user(user)


class CatalystAuthProvider(AuthProvider):
    """Catalyst Authentication (Cloud Scale service #17).

    Flow: frontend signs in via the Catalyst Web SDK; the resulting session/token
    is sent to this backend, which resolves the Catalyst user and maps them to a
    local police profile carrying role + jurisdiction.

    The Catalyst Python SDK (`zcatalyst-sdk`) is imported lazily so that local
    development, where the SDK and Catalyst environment are absent, is unaffected.
    """

    def authenticate(self, db: Session, credential: str) -> Principal:
        try:
            import zcatalyst_sdk  # type: ignore

            app = zcatalyst_sdk.initialize()
            catalyst_user = app.authentication().get_current_user()
        except ImportError as exc:
            raise AuthError("Catalyst SDK unavailable in this environment") from exc
        except Exception as exc:  # noqa: BLE001 — SDK/network/session failures
            raise AuthError("Catalyst session could not be verified") from exc

        if not catalyst_user:
            raise AuthError("No active Catalyst session")

        email = (catalyst_user.get("email_id") or "").lower()
        user = db.scalar(select(User).where(User.username == email))
        if user:
            return _principal_from_user(user)

        # Known Catalyst identity without a local police profile yet:
        # least-privilege default (station-less SHO sees nothing until mapped).
        return Principal(
            user_id=None, username=email or "catalyst-user",
            full_name=catalyst_user.get("first_name", "Catalyst User"),
            role="SHO", district_id=None, station_id=None,
        )


def _principal_from_user(user: User) -> Principal:
    return Principal(user_id=user.id, username=user.username, full_name=user.full_name,
                     role=user.role, district_id=user.district_id, station_id=user.station_id)


_PROVIDERS: dict[str, type[AuthProvider]] = {
    "local": LocalAuthProvider,
    "catalyst": CatalystAuthProvider,
}


def get_auth_provider() -> AuthProvider:
    return _PROVIDERS.get(AUTH_PROVIDER, LocalAuthProvider)()
