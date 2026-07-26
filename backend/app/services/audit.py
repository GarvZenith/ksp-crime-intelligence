"""Audit trail service.

Every authenticated data access is written to `audit_logs`. For a police record
system this is not optional — it answers "which officer accessed which record,
when, and from where", which is required for accountability and investigations
into misuse of criminal records.

Writes are best-effort: an audit failure must never break the user's request,
but it is logged to stdout so it surfaces in Catalyst logs.
"""
from __future__ import annotations
from typing import Optional

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.entities import AuditLog

# Paths that are noise rather than data access
_SKIP_PREFIXES = ("/health", "/docs", "/openapi.json", "/redoc", "/favicon")


def should_audit(path: str) -> bool:
    return not path.startswith(_SKIP_PREFIXES)


def record_audit(db: Optional[Session] = None, *, username: str, action: str, resource: str,
                 status_code: int, user_id: Optional[int] = None, query: Optional[str] = None,
                 ip: Optional[str] = None, duration_ms: int = 0) -> None:
    own_session = db is None
    session = db or SessionLocal()
    try:
        session.add(AuditLog(
            user_id=user_id, username=username, action=action,
            resource=resource[:160], query=(query or None) and query[:400],
            status_code=status_code, ip_address=ip, duration_ms=duration_ms))
        session.commit()
    except Exception as exc:  # noqa: BLE001 — audit must never break a request
        print(f"[audit] write failed: {exc}")
        try:
            session.rollback()
        except Exception:  # noqa: BLE001
            pass
    finally:
        if own_session:
            session.close()
