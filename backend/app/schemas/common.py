"""Pydantic response schemas — the API contract shared with the frontend."""
from __future__ import annotations

from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DistrictOut(ORMModel):
    id: int
    name: str
    region: str
    lat: float
    lon: float
    population: int
    urbanization_index: float


class StationOut(ORMModel):
    id: int
    district_id: int
    name: str
    lat: float
    lon: float


class CaseOut(ORMModel):
    id: int
    fir_number: str
    crime_type: str
    description: str
    district_id: int
    station_id: int
    lat: float
    lon: float
    occurred_at: datetime
    status: str
    severity: int
    weapon_used: Optional[str] = None
    property_value: float
    mo_tags: str


class CaseListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[CaseOut]


class OffenderOut(ORMModel):
    id: int
    name: str
    age: int
    gender: str
    home_district_id: int
    known_gang: Optional[str] = None
    mo_signature: Optional[str] = None


class OffenderDetailOut(OffenderOut):
    case_count: int = 0
    cases: list[CaseOut] = []


class AlertOut(ORMModel):
    id: int
    type: str
    district_id: int
    crime_type: str
    message: str
    severity: str
    created_at: datetime
    is_active: bool


class APIResult(BaseModel):
    """Generic envelope for analytics/AI payloads."""
    data: Any
