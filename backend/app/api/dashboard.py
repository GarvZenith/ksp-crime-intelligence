"""Dashboard KPI + chart endpoints."""
from __future__ import annotations
from typing import Optional

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case as sqlcase
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import Case, District, Offender, PoliceStation

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

from app.core.config import reference_now as NOW  # single source (env-configurable)


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    now = NOW()
    last30 = now - timedelta(days=30)
    prev30 = now - timedelta(days=60)

    total = db.scalar(select(func.count(Case.id)))
    open_cases = db.scalar(select(func.count(Case.id)).where(Case.status.in_(["Open", "Under Investigation"])))
    recent = db.scalar(select(func.count(Case.id)).where(Case.occurred_at >= last30))
    previous = db.scalar(select(func.count(Case.id)).where(
        Case.occurred_at >= prev30, Case.occurred_at < last30))
    delta_pct = round(100 * (recent - previous) / previous, 1) if previous else 0.0

    return {
        "total_cases": total,
        "open_cases": open_cases,
        "cases_last_30d": recent,
        "delta_vs_prev_30d_pct": delta_pct,
        "districts": db.scalar(select(func.count(District.id))),
        "police_stations": db.scalar(select(func.count(PoliceStation.id))),
        "offenders_tracked": db.scalar(select(func.count(Offender.id))),
        "avg_severity_30d": round(
            db.scalar(select(func.avg(Case.severity)).where(Case.occurred_at >= last30)) or 0, 2),
    }


@router.get("/timeseries")
def timeseries(
    db: Session = Depends(get_db),
    district_id: Optional[int] = None,
    crime_type: Optional[str] = None,
    months: int = Query(12, ge=1, le=24),
    granularity: str = Query("month", pattern="^(day|week|month)$"),
):
    now = NOW()
    since = now - timedelta(days=months * 30)
    fmt = {"day": "%Y-%m-%d", "week": "%Y-%W", "month": "%Y-%m"}[granularity]
    bucket = func.strftime(fmt, Case.occurred_at)

    stmt = (select(bucket.label("bucket"), func.count().label("count"))
            .where(Case.occurred_at >= since))
    if district_id:
        stmt = stmt.where(Case.district_id == district_id)
    if crime_type:
        stmt = stmt.where(Case.crime_type == crime_type)
    rows = db.execute(stmt.group_by("bucket").order_by("bucket")).all()
    return [{"bucket": b, "count": c} for b, c in rows]


@router.get("/distribution")
def distribution(
    db: Session = Depends(get_db),
    by: str = Query("crime_type", pattern="^(crime_type|district|time_of_day|status|severity)$"),
    months: int = Query(12, ge=1, le=24),
):
    since = NOW() - timedelta(days=months * 30)
    if by == "crime_type":
        col = Case.crime_type
    elif by == "district":
        col = District.name
    elif by == "status":
        col = Case.status
    elif by == "severity":
        col = Case.severity
    else:  # time_of_day buckets
        col = sqlcase(
            (func.strftime("%H", Case.occurred_at).between("00", "05"), "Night (00-06)"),
            (func.strftime("%H", Case.occurred_at).between("06", "11"), "Morning (06-12)"),
            (func.strftime("%H", Case.occurred_at).between("12", "17"), "Afternoon (12-18)"),
            else_="Evening (18-24)",
        )

    stmt = select(col.label("key"), func.count().label("count")).where(Case.occurred_at >= since)
    if by == "district":
        stmt = stmt.join(District, District.id == Case.district_id)
    rows = db.execute(stmt.group_by("key").order_by(func.count().desc())).all()
    return [{"key": k, "count": c} for k, c in rows]


@router.get("/map-points")
def map_points(
    db: Session = Depends(get_db),
    district_id: Optional[int] = None,
    crime_type: Optional[str] = None,
    months: int = Query(6, ge=1, le=24),
    limit: int = Query(3000, le=10000),
):
    """Raw incident points for the Leaflet map layer."""
    since = NOW() - timedelta(days=months * 30)
    stmt = select(Case.id, Case.lat, Case.lon, Case.crime_type, Case.severity,
                  Case.occurred_at).where(Case.occurred_at >= since)
    if district_id:
        stmt = stmt.where(Case.district_id == district_id)
    if crime_type:
        stmt = stmt.where(Case.crime_type == crime_type)
    rows = db.execute(stmt.limit(limit)).all()
    return [
        {"id": i, "lat": la, "lon": lo, "type": t, "severity": s, "occurred_at": oa.isoformat()}
        for i, la, lo, t, s, oa in rows
    ]


@router.get("/districts")
def districts(db: Session = Depends(get_db)):
    rows = db.execute(select(District)).scalars().all()
    return [{"id": d.id, "name": d.name, "region": d.region, "lat": d.lat, "lon": d.lon,
             "population": d.population} for d in rows]
