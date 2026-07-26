"""Offender profile endpoints — repeat offender tracking, MO history."""
from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import Case, CaseOffender, Offender
from app.schemas.common import CaseOut, OffenderOut

router = APIRouter(prefix="/offenders", tags=["offenders"])


@router.get("")
def list_offenders(
    db: Session = Depends(get_db),
    gang: Optional[str] = None,
    district_id: Optional[int] = None,
    repeat_only: bool = False,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
):
    counts = (
        select(CaseOffender.offender_id, func.count().label("case_count"))
        .group_by(CaseOffender.offender_id)
        .subquery()
    )
    stmt = select(Offender, func.coalesce(counts.c.case_count, 0).label("case_count")).outerjoin(
        counts, Offender.id == counts.c.offender_id
    )
    if gang:
        stmt = stmt.where(Offender.known_gang == gang)
    if district_id:
        stmt = stmt.where(Offender.home_district_id == district_id)
    if repeat_only:
        stmt = stmt.where(func.coalesce(counts.c.case_count, 0) >= 3)
    if search:
        stmt = stmt.where(Offender.name.like(f"%{search}%"))

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.execute(
        stmt.order_by(func.coalesce(counts.c.case_count, 0).desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "total": total or 0, "page": page, "page_size": page_size,
        "items": [
            {**OffenderOut.model_validate(o).model_dump(), "case_count": cc}
            for o, cc in rows
        ],
    }


@router.get("/{offender_id}")
def get_offender(offender_id: int, db: Session = Depends(get_db)):
    off = db.get(Offender, offender_id)
    if not off:
        raise HTTPException(404, "Offender not found")
    rows = db.execute(
        select(Case, CaseOffender.role).join(CaseOffender, CaseOffender.case_id == Case.id)
        .where(CaseOffender.offender_id == offender_id)
        .order_by(Case.occurred_at.desc())
    ).all()

    # MO profile: tag frequency across linked cases (recurring Modus Operandi)
    tag_freq: dict[str, int] = {}
    districts: set[int] = set()
    for case, _ in rows:
        districts.add(case.district_id)
        for t in filter(None, case.mo_tags.split(",")):
            tag_freq[t] = tag_freq.get(t, 0) + 1

    return {
        "offender": OffenderOut.model_validate(off),
        "case_count": len(rows),
        "jurisdictions_spanned": len(districts),
        "mo_profile": sorted(
            ({"tag": t, "count": c} for t, c in tag_freq.items()),
            key=lambda x: -x["count"],
        )[:8],
        "cases": [
            {**CaseOut.model_validate(c).model_dump(), "role": role} for c, role in rows
        ],
    }


@router.get("/meta/gangs")
def list_gangs(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Offender.known_gang, func.count())
        .where(Offender.known_gang != "")
        .group_by(Offender.known_gang)
    ).all()
    return [{"gang": g, "members": n} for g, n in rows if g]
