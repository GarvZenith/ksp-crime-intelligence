"""Case explorer endpoints — filterable, paginated."""
from __future__ import annotations
from typing import Optional

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.deps import Scope, scope
from app.core.database import get_db
from app.models.entities import Case, CaseOffender, CaseVictim, Offender, Victim
from app.schemas.common import CaseListOut, CaseOut

router = APIRouter(prefix="/cases", tags=["cases"])


def _apply_filters(stmt, district_id, station_id, crime_type, status, severity_min,
                   date_from, date_to, search):
    if district_id:
        stmt = stmt.where(Case.district_id == district_id)
    if station_id:
        stmt = stmt.where(Case.station_id == station_id)
    if crime_type:
        stmt = stmt.where(Case.crime_type == crime_type)
    if status:
        # comma-separated list supported: status=Open,Under Investigation
        # (dashboard ka "Open Cases" dono ko milakar ginta hai)
        statuses = [s.strip() for s in status.split(",") if s.strip()]
        stmt = (stmt.where(Case.status.in_(statuses)) if len(statuses) > 1
                else stmt.where(Case.status == statuses[0]))
    if severity_min:
        stmt = stmt.where(Case.severity >= severity_min)
    if date_from:
        stmt = stmt.where(Case.occurred_at >= date_from)
    if date_to:
        stmt = stmt.where(Case.occurred_at <= date_to)
    if search:
        # Full-text style match — crime type bhi included, taaki "fraud" likhne par
        # Fraud-type cases bhi aayein (sirf description match nahi).
        like = f"%{search}%"
        stmt = stmt.where(Case.description.like(like) | Case.fir_number.like(like)
                          | Case.mo_tags.like(like) | Case.crime_type.like(like))
    return stmt


@router.get("", response_model=CaseListOut)
def list_cases(
    db: Session = Depends(get_db),
    sc: Scope = Depends(scope),
    district_id: Optional[int] = None,
    station_id: Optional[int] = None,
    crime_type: Optional[str] = None,
    status: Optional[str] = None,
    severity_min: Optional[int] = Query(None, ge=1, le=5),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
):
    # Jurisdiction enforcement: requested filters can NARROW but never WIDEN
    # the caller's scope (SHO -> own station, SP -> own district, SCRB -> all).
    base = _apply_filters(select(Case), sc.district(district_id), sc.station(station_id),
                          crime_type, status, severity_min, date_from, date_to, search)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.scalars(
        base.order_by(Case.occurred_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return CaseListOut(total=total or 0, page=page, page_size=page_size, items=rows)


def fetch_case_detail(case_id: int, db: Session, sc: Optional[Scope] = None) -> dict:
    """Case detail with jurisdiction enforcement.

    Shared by the route below and by the AI/report endpoints, so scope is
    enforced identically everywhere a full case record can be reached.
    """
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")

    # Out-of-jurisdiction records return 404, not 403 — a 403 would confirm the
    # record exists, leaking information to an officer who may not access it.
    if sc is not None:
        allowed_district = sc.district(None)
        allowed_station = sc.station(None)
        if allowed_district is not None and case.district_id != allowed_district:
            raise HTTPException(404, "Case not found")
        if allowed_station is not None and case.station_id != allowed_station:
            raise HTTPException(404, "Case not found")

    offenders = db.execute(
        select(Offender, CaseOffender.role).join(CaseOffender).where(CaseOffender.case_id == case_id)
    ).all()
    victims = db.scalars(
        select(Victim).join(CaseVictim).where(CaseVictim.case_id == case_id)
    ).all()
    return {
        "case": CaseOut.model_validate(case),
        "district": case.district.name,
        "station": case.station.name,
        "offenders": [
            {"id": o.id, "name": o.name, "age": o.age, "gang": o.known_gang, "role": role}
            for o, role in offenders
        ],
        "victims": [{"id": v.id, "name": v.name, "age": v.age, "gender": v.gender} for v in victims],
    }


@router.get("/{case_id}")
def get_case(case_id: int, db: Session = Depends(get_db), sc: Scope = Depends(scope)):
    return fetch_case_detail(case_id, db, sc)
