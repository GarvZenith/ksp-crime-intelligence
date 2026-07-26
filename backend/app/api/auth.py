"""Authentication endpoints."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.deps import Scope, current_user, scope
from app.auth.provider import (AUTH_PROVIDER, AuthError, LocalAuthProvider, Principal)
from app.core.database import get_db
from app.models.entities import User
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Username/password sign-in (local provider).

    When KSP_AUTH_PROVIDER=catalyst, sign-in happens in the frontend through the
    Catalyst Web SDK and this endpoint is not used.
    """
    if AUTH_PROVIDER != "local":
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Sign in through Catalyst Authentication")
    client_ip = request.client.host if request.client else None
    path = request.url.path  # full path — audit log mein consistent rahe

    try:
        token, principal = LocalAuthProvider().login(db, payload.username, payload.password)
    except AuthError as exc:
        record_audit(db, username=payload.username, action="POST", resource=path,
                     status_code=401, ip=client_ip)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc

    user = db.get(User, principal.user_id)
    if user:
        user.last_login = datetime.now()
        db.commit()
    record_audit(db, username=principal.username, user_id=principal.user_id,
                 action="POST", resource=path, status_code=200, ip=client_ip)
    return LoginResponse(access_token=token, user=_user_payload(principal))


@router.get("/me")
def me(user: Principal = Depends(current_user), sc: Scope = Depends(scope)):
    return {**_user_payload(user), "scope": sc.describe(), "auth_provider": AUTH_PROVIDER}


def _user_payload(p: Principal) -> dict:
    return {
        "username": p.username, "full_name": p.full_name, "role": p.role,
        "district_id": p.district_id, "station_id": p.station_id,
    }
