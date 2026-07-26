"""SQLAlchemy ORM models — mirrors docs/04_Database_Schema.md."""
from __future__ import annotations
from typing import Optional

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class District(Base):
    __tablename__ = "districts"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    region: Mapped[str] = mapped_column(String(64))
    lat: Mapped[float]
    lon: Mapped[float]
    population: Mapped[int]
    urbanization_index: Mapped[float]

    stations: Mapped[list["PoliceStation"]] = relationship(back_populates="district")
    cases: Mapped[list["Case"]] = relationship(back_populates="district")
    socio: Mapped["SocioEconomicProfile"] = relationship(back_populates="district", uselist=False)


class PoliceStation(Base):
    __tablename__ = "police_stations"
    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    name: Mapped[str] = mapped_column(String(96))
    lat: Mapped[float]
    lon: Mapped[float]

    district: Mapped[District] = relationship(back_populates="stations")


class SocioEconomicProfile(Base):
    __tablename__ = "socio_economic_profiles"
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), primary_key=True)
    literacy_rate: Mapped[float]
    unemployment_rate: Mapped[float]
    per_capita_income: Mapped[int]
    population_density: Mapped[int]
    police_stations_count: Mapped[int]

    district: Mapped[District] = relationship(back_populates="socio")


class Case(Base):
    __tablename__ = "cases"
    id: Mapped[int] = mapped_column(primary_key=True)
    fir_number: Mapped[str] = mapped_column(String(32), index=True)
    crime_type: Mapped[str] = mapped_column(String(32), index=True)
    description: Mapped[str] = mapped_column(Text)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("police_stations.id"), index=True)
    lat: Mapped[float]
    lon: Mapped[float]
    occurred_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    reported_at: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(32))
    severity: Mapped[int]
    weapon_used: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    property_value: Mapped[float] = mapped_column(Float, default=0)
    mo_tags: Mapped[str] = mapped_column(String(255), default="")

    district: Mapped[District] = relationship(back_populates="cases")
    station: Mapped[PoliceStation] = relationship()
    offender_links: Mapped[list["CaseOffender"]] = relationship(back_populates="case")
    victim_links: Mapped[list["CaseVictim"]] = relationship(back_populates="case")


Index("ix_cases_type_date", Case.crime_type, Case.occurred_at)


class Offender(Base):
    __tablename__ = "offenders"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    age: Mapped[int]
    gender: Mapped[str] = mapped_column(String(1))
    home_district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"))
    known_gang: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    mo_signature: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    first_arrest_date: Mapped[date] = mapped_column(Date)

    case_links: Mapped[list["CaseOffender"]] = relationship(back_populates="offender")


class Victim(Base):
    __tablename__ = "victims"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    age: Mapped[int]
    gender: Mapped[str] = mapped_column(String(1))

    case_links: Mapped[list["CaseVictim"]] = relationship(back_populates="victim")


class CaseOffender(Base):
    __tablename__ = "case_offenders"
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"), primary_key=True)
    offender_id: Mapped[int] = mapped_column(ForeignKey("offenders.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(16), default="Suspect")

    case: Mapped[Case] = relationship(back_populates="offender_links")
    offender: Mapped[Offender] = relationship(back_populates="case_links")


class CaseVictim(Base):
    __tablename__ = "case_victims"
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"), primary_key=True)
    victim_id: Mapped[int] = mapped_column(ForeignKey("victims.id"), primary_key=True)

    case: Mapped[Case] = relationship(back_populates="victim_links")
    victim: Mapped[Victim] = relationship(back_populates="case_links")


class User(Base):
    """Police personnel account.

    Roles define both UI capability and DATA SCOPE:
      SCRB_ADMIN  — state-wide access (State Crime Records Bureau)
      DISTRICT_SP — only their district's records
      SHO         — only their police station's records
    """
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(96))
    password_hash: Mapped[str] = mapped_column(String(160))
    role: Mapped[str] = mapped_column(String(24))            # SCRB_ADMIN|DISTRICT_SP|SHO
    rank: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    district_id: Mapped[Optional[int]] = mapped_column(ForeignKey("districts.id"), nullable=True)
    station_id: Mapped[Optional[int]] = mapped_column(ForeignKey("police_stations.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class AuditLog(Base):
    """Immutable access trail — legally required for police record systems.

    Every authenticated data access is recorded: who, what, when, from where.
    """
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(16))          # HTTP method
    resource: Mapped[str] = mapped_column(String(160), index=True)  # path
    query: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    status_code: Mapped[int] = mapped_column(Integer)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(24))          # SPIKE | ANOMALY | EMERGING_PATTERN
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"))
    crime_type: Mapped[str] = mapped_column(String(32))
    message: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(8))       # LOW | MEDIUM | HIGH
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    district: Mapped[District] = relationship()
