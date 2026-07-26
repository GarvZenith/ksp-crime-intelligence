"""AI endpoints — NL search, case summary, strategic insights."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.nl_search import execute_search
from app.ai.summary import strategic_insights, summarize_case
from app.analytics.network import full_network
from app.analytics.risk import district_risk
from app.analytics.trends import detect_spikes, emerging_trends
from app.api.cases import fetch_case_detail
from app.auth.deps import Scope, scope
from app.core.database import get_db
from app.services.data_loader import frame

router = APIRouter(prefix="/ai", tags=["ai"])


class SearchRequest(BaseModel):
    query: str
    limit: int = 50


@router.post("/search")
def search(req: SearchRequest):
    return execute_search(req.query, frame("cases"), frame("districts"), req.limit)


@router.post("/summarize/{case_id}")
def summarize(case_id: int, db: Session = Depends(get_db), sc: Scope = Depends(scope)):
    detail = fetch_case_detail(case_id, db, sc)  # 404 if missing or out of jurisdiction
    case_detail = {
        "fir_number": detail["case"].fir_number,
        "crime_type": detail["case"].crime_type,
        "severity": detail["case"].severity,
        "occurred_at": detail["case"].occurred_at.isoformat(),
        "status": detail["case"].status,
        "mo_tags": detail["case"].mo_tags,
        "district": detail["district"],
        "station": detail["station"],
        "offenders": detail["offenders"],
    }
    return summarize_case(case_id, frame("cases"), case_detail)


@router.get("/insights")
def insights():
    cases, districts = frame("cases"), frame("districts")
    return strategic_insights(
        spikes=detect_spikes(cases, districts),
        trends=emerging_trends(cases),
        risk=district_risk(cases, districts),
        network=full_network(frame("case_offenders"), frame("offenders")),
    )
