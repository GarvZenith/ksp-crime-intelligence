"""Alert endpoints."""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import reference_now
from app.core.database import get_db
from app.models.entities import Alert, Case, District
from app.schemas.common import AlertOut, CaseOut
from app.services.alert_engine import refresh_alerts

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut])
def list_alerts(db: Session = Depends(get_db), active_only: bool = True):
    stmt = select(Alert).order_by(Alert.severity.desc(), Alert.created_at.desc())
    if active_only:
        stmt = stmt.where(Alert.is_active.is_(True))
    return db.scalars(stmt).all()


@router.get("/{alert_id}")
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    """Alert detail + investigative context (recent related cases, 30d trend)."""
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(404, "Alert not found")

    district = db.get(District, alert.district_id)
    now = reference_now()
    since = now - timedelta(days=30)
    prev_since = now - timedelta(days=60)

    def _count(start, end):
        return db.scalar(
            select(func.count(Case.id)).where(
                Case.district_id == alert.district_id,
                Case.crime_type == alert.crime_type,
                Case.occurred_at >= start, Case.occurred_at < end)) or 0

    recent_cases = db.scalars(
        select(Case)
        .where(Case.district_id == alert.district_id, Case.crime_type == alert.crime_type)
        .order_by(Case.occurred_at.desc()).limit(10)
    ).all()

    return {
        "alert": AlertOut.model_validate(alert),
        "district": district.name if district else f"District {alert.district_id}",
        "context": {
            "cases_last_30d": _count(since, now),
            "cases_prev_30d": _count(prev_since, since),
            "open_cases": db.scalar(
                select(func.count(Case.id)).where(
                    Case.district_id == alert.district_id,
                    Case.crime_type == alert.crime_type,
                    Case.status.in_(["Open", "Under Investigation"]))) or 0,
        },
        "recent_cases": [CaseOut.model_validate(c) for c in recent_cases],
    }


@router.post("/refresh")
def refresh(db: Session = Depends(get_db)):
    return refresh_alerts(db)
