"""FastAPI dependencies for authentication, roles, and jurisdiction scoping."""
from __future__ import annotations
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.provider import AuthError, Principal, get_auth_provider
from app.core.database import get_db

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Authentication required",
    headers={"WWW-Authenticate": "Bearer"},
)


def current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Principal:
    """Resolves the caller from the Authorization header. Raises 401 otherwise."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise _UNAUTHORIZED
    credential = authorization.split(" ", 1)[1].strip()
    try:
        return get_auth_provider().authenticate(db, credential)
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc),
                            headers={"WWW-Authenticate": "Bearer"}) from exc


def require_roles(*roles: str):
    """Route guard: `Depends(require_roles("SCRB_ADMIN"))`."""
    def _guard(user: Principal = Depends(current_user)) -> Principal:
        if user.role not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Requires role: {' or '.join(roles)}. Your role: {user.role}")
        return user
    return _guard


class Scope:
    """Jurisdiction scope derived from the caller's role.

    SCRB_ADMIN  -> unrestricted (state-wide)
    DISTRICT_SP -> pinned to their district
    SHO         -> pinned to their police station

    Requested filters are never allowed to widen the scope: a SHO asking for a
    different district gets their own station's data, not the requested one.
    """

    def __init__(self, user: Principal):
        self.user = user

    def district(self, requested: Optional[int]) -> Optional[int]:
        if self.user.role == "SCRB_ADMIN":
            return requested
        return self.user.district_id

    def station(self, requested: Optional[int]) -> Optional[int]:
        if self.user.role == "SHO":
            return self.user.station_id
        return requested

    def describe(self) -> str:
        if self.user.role == "SCRB_ADMIN":
            return "State-wide (Karnataka)"
        if self.user.role == "DISTRICT_SP":
            return f"District #{self.user.district_id}"
        return f"Police Station #{self.user.station_id}"


def scope(user: Principal = Depends(current_user)) -> Scope:
    return Scope(user)
