"""Analytics endpoints — thin wrappers over pure analytics functions."""
from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.analytics.anomaly import detect_anomalies
from app.analytics.hotspot import detect_hotspots
from app.analytics.network import ego_network, full_network
from app.analytics.risk import district_risk, socio_correlation
from app.analytics.similarity import get_index
from app.analytics.trends import detect_spikes, emerging_trends
from app.services.data_loader import frame

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/hotspots")
def hotspots(
    district_id: Optional[int] = None,
    crime_type: Optional[str] = None,
    eps_km: float = Query(2.0, ge=0.2, le=10),
    min_samples: int = Query(15, ge=3, le=100),
):
    cases = frame("cases")
    if district_id:
        cases = cases[cases["district_id"] == district_id]
    if crime_type:
        cases = cases[cases["crime_type"] == crime_type]
    return {"hotspots": detect_hotspots(cases, eps_km, min_samples)}


@router.get("/similar-cases/{case_id}")
def similar_cases(case_id: int, top_k: int = Query(10, ge=1, le=50)):
    cases = frame("cases")
    results = get_index(cases).similar(case_id, top_k)
    if not results and case_id not in set(cases["id"]):
        raise HTTPException(404, "Case not found")
    detail = cases.set_index("id")
    for r in results:
        row = detail.loc[r["case_id"]]
        r.update(fir_number=row["fir_number"], crime_type=row["crime_type"],
                 district_id=int(row["district_id"]), occurred_at=str(row["occurred_at"]),
                 description=row["description"][:160])
    return {"case_id": case_id, "similar": results}


@router.get("/network")
def network(offender_id: Optional[int] = None, depth: int = Query(2, ge=1, le=4),
            min_component_size: int = Query(3, ge=2, le=10)):
    co, off = frame("case_offenders"), frame("offenders")
    if offender_id:
        return ego_network(offender_id, co, off, depth)
    return full_network(co, off, min_component_size)


@router.get("/trends")
def trends(months: int = Query(6, ge=3, le=24)):
    return {"emerging": emerging_trends(frame("cases"), months)}


@router.get("/spikes")
def spikes(z_threshold: float = Query(2.0, ge=1.0, le=5.0)):
    return {"spikes": detect_spikes(frame("cases"), frame("districts"), z_threshold)}


@router.get("/anomalies")
def anomalies(top_k: int = Query(30, ge=5, le=100)):
    return {"anomalies": detect_anomalies(frame("cases"), top_k)}


@router.get("/risk-map")
def risk_map():
    return {"districts": district_risk(frame("cases"), frame("districts"))}


@router.get("/socio-correlation")
def socio():
    return socio_correlation(frame("cases"), frame("districts"), frame("socio"))
