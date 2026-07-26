"""Report generation endpoints — returns downloadable PDFs."""
from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.summary import strategic_insights, summarize_case
from app.analytics.hotspot import detect_hotspots
from app.analytics.network import full_network
from app.analytics.risk import district_risk
from app.analytics.trends import detect_spikes, emerging_trends
from app.api.cases import fetch_case_detail
from app.api.dashboard import summary as dashboard_summary
from app.auth.deps import Scope, scope
from app.core.database import get_db
from app.reports.pdf_generator import case_report, district_report
from app.services.data_loader import frame

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportRequest(BaseModel):
    type: str  # "case" | "district"
    case_id: Optional[int] = None
    district_id: Optional[int] = None  # None => state-wide


@router.post("/generate")
def generate(req: ReportRequest, db: Session = Depends(get_db), sc: Scope = Depends(scope)):
    if req.type == "case":
        if not req.case_id:
            raise HTTPException(422, "case_id required for case report")
        detail = fetch_case_detail(req.case_id, db, sc)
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
        ai = summarize_case(req.case_id, frame("cases"), case_detail)
        pdf = case_report(detail, ai)
        fname = f"investigation_report_{detail['case'].fir_number.replace('/', '-')}.pdf"

    elif req.type == "district":
        cases, districts = frame("cases"), frame("districts")
        name = "Karnataka (State-wide)"
        scoped = cases
        if req.district_id:
            row = districts[districts["id"] == req.district_id]
            if row.empty:
                raise HTTPException(404, "District not found")
            name = row.iloc[0]["name"]
            scoped = cases[cases["district_id"] == req.district_id]

        spikes = detect_spikes(cases, districts)
        risk = district_risk(cases, districts)
        insights = strategic_insights(
            spikes=spikes, trends=emerging_trends(cases), risk=risk,
            network=full_network(frame("case_offenders"), frame("offenders")))
        kpis = dashboard_summary(db)
        hotspots = detect_hotspots(scoped, eps_km=2.0, min_samples=12)
        pdf = district_report(name, kpis, spikes, risk, hotspots, insights["brief"])
        fname = f"intelligence_brief_{name.split()[0].lower()}.pdf"
    else:
        raise HTTPException(422, "type must be 'case' or 'district'")

    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{fname}"'})
