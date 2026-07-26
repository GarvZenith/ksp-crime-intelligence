"""Audit trail viewer — SCRB_ADMIN only.

Demonstrates accountability: leadership can review exactly which officer accessed
which records. Records are read-only by design (no update/delete endpoints).
"""
from __future__ import annotations
from typing import Optional

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.deps import require_roles
from app.auth.provider import Principal
from app.core.database import get_db
from app.models.entities import AuditLog

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_audit(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_roles("SCRB_ADMIN")),
    username: Optional[str] = None,
    since: Optional[datetime] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    stmt = select(AuditLog)
    if username:
        stmt = stmt.where(AuditLog.username == username)
    if since:
        stmt = stmt.where(AuditLog.timestamp >= since)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(AuditLog.timestamp.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "total": total, "page": page, "page_size": page_size,
        "items": [{
            "id": r.id, "username": r.username, "action": r.action,
            "resource": r.resource, "query": r.query, "status_code": r.status_code,
            "ip_address": r.ip_address, "duration_ms": r.duration_ms,
            "timestamp": r.timestamp.isoformat(),
        } for r in rows],
    }


@router.get("/summary")
def audit_summary(db: Session = Depends(get_db),
                  _: Principal = Depends(require_roles("SCRB_ADMIN"))):
    by_user = db.execute(
        select(AuditLog.username, func.count()).group_by(AuditLog.username)
        .order_by(func.count().desc()).limit(10)).all()
    by_resource = db.execute(
        select(AuditLog.resource, func.count()).group_by(AuditLog.resource)
        .order_by(func.count().desc()).limit(10)).all()
    failed = db.scalar(
        select(func.count()).select_from(AuditLog).where(AuditLog.status_code >= 400)) or 0
    return {
        "total_events": db.scalar(select(func.count()).select_from(AuditLog)) or 0,
        "failed_events": failed,
        "top_users": [{"username": u, "events": n} for u, n in by_user],
        "top_resources": [{"resource": r, "events": n} for r, n in by_resource],
    }
