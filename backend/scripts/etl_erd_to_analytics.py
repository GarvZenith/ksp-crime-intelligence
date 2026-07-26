"""
ETL: Official ERD format  ->  Analytics format
==============================================
Reads data/erd/*.csv (official Karnataka Police FIR schema) and produces
data/*.csv (the analytical tables the backend seeds from).

This is the "OFFICIAL SCHEMA = source of truth" path:
    generate_erd_data.py  ->  data/erd/*   ->  [this ETL]  ->  data/*  ->  seed_db.py

Mapping (see docs 09_ERD_Alignment_Catalyst.md):
    districts            <- District + _district_profile
    police_stations      <- Unit (deterministic station coords from centroid)
    socio_economic_...   <- _district_profile
    cases                <- CaseMaster (+ CrimeSubHead, CaseStatus, _case_analytics_ext)
    offenders            <- _offender_master
    case_offenders       <- Accused + _accused_offender_map
    victims / case_...   <- Victim

Ethics note: ComplainantDetails caste/religion/occupation exist in the ERD but are
NOT propagated to analytics — profiling avoidance is deliberate.

Usage:  python scripts/etl_erd_to_analytics.py
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent / "data"
ERD = BASE / "erd"


def _read(name: str) -> pd.DataFrame:
    path = ERD / f"{name}.csv"
    if not path.exists():
        raise SystemExit(f"Missing {path} — run generate_erd_data.py first")
    return pd.read_csv(path)


def stable_jitter(seed_str: str, base: float, span: float = 0.08) -> float:
    """Deterministic small offset from a string key (station coords)."""
    h = int(hashlib.md5(seed_str.encode()).hexdigest(), 16)
    frac = (h % 10_000) / 10_000  # 0..1
    return base + (frac - 0.5) * span


def main() -> None:
    district = _read("District")
    profile = _read("_district_profile")
    unit = _read("Unit")
    casemaster = _read("CaseMaster")
    subhead = _read("CrimeSubHead")
    status = _read("CaseStatusMaster")
    case_ext = _read("_case_analytics_ext")
    offender_master = _read("_offender_master")
    accused = _read("Accused")
    acc_map = _read("_accused_offender_map")
    victim = _read("Victim")

    # ---------- districts ----------
    districts = district.merge(profile, on="DistrictID")
    districts_out = pd.DataFrame({
        "id": districts["DistrictID"],
        "name": districts["DistrictName"],
        "region": districts["region"],
        "lat": districts["latitude"],
        "lon": districts["longitude"],
        "population": districts["population"],
        "urbanization_index": districts["urbanization_index"],
    })

    # ---------- police_stations (deterministic coords from district centroid) ----------
    cent = districts.set_index("DistrictID")[["latitude", "longitude"]]
    stations_out = pd.DataFrame({
        "id": unit["UnitID"],
        "district_id": unit["DistrictID"],
        "name": unit["UnitName"],
        "lat": [round(stable_jitter(f"lat{r.UnitID}", cent.loc[r.DistrictID, "latitude"], 0.18), 6)
                for r in unit.itertuples()],
        "lon": [round(stable_jitter(f"lon{r.UnitID}", cent.loc[r.DistrictID, "longitude"], 0.18), 6)
                for r in unit.itertuples()],
    })

    # ---------- socio_economic_profiles ----------
    st_count = unit.groupby("DistrictID").size()
    socio_out = pd.DataFrame({
        "district_id": profile["DistrictID"],
        "literacy_rate": profile["literacy_rate"],
        "unemployment_rate": profile["unemployment_rate"],
        "per_capita_income": profile["per_capita_income"],
        "population_density": profile["population_density"],
        "police_stations_count": profile["DistrictID"].map(st_count).fillna(0).astype(int),
    })

    # ---------- cases ----------
    unit_to_district = unit.set_index("UnitID")["DistrictID"]
    cm = casemaster.merge(case_ext, on="CaseMasterID")
    cases_out = pd.DataFrame({
        "id": cm["CaseMasterID"],
        "fir_number": cm["CrimeNo"],
        "crime_type": cm["crime_type"],
        "description": cm["BriefFacts"],
        "district_id": cm["PoliceStationID"].map(unit_to_district),
        "station_id": cm["PoliceStationID"],
        "lat": cm["latitude"],
        "lon": cm["longitude"],
        "occurred_at": cm["IncidentFromDate"],
        "reported_at": cm["InfoReceivedPSDate"],
        "status": cm["status_name"],
        "severity": cm["severity"],
        "weapon_used": cm["weapon_used"].fillna(""),
        "property_value": cm["property_value"],
        "mo_tags": cm["mo_tags"],
    })

    # ---------- offenders ----------
    offenders_out = pd.DataFrame({
        "id": offender_master["offender_id"],
        "name": offender_master["name"],
        "age": offender_master["age"],
        "gender": offender_master["gender"],
        "home_district_id": offender_master["home_district_id"],
        "known_gang": offender_master["known_gang"].fillna(""),
        "mo_signature": offender_master["mo_signature"].fillna(""),
        "first_arrest_date": offender_master["first_arrest_date"],
    })

    # ---------- case_offenders ----------
    ao = accused.merge(acc_map, on="AccusedMasterID")
    case_off_out = pd.DataFrame({
        "case_id": ao["CaseMasterID"],
        "offender_id": ao["offender_id"],
        "role": ao["role"],
    }).drop_duplicates(subset=["case_id", "offender_id"])

    # ---------- victims / case_victims ----------
    victims_out = pd.DataFrame({
        "id": victim["VictimMasterID"],
        "name": victim["VictimName"],
        "age": victim["AgeYear"],
        "gender": victim["GenderID"],
    })
    case_vic_out = pd.DataFrame({
        "case_id": victim["CaseMasterID"],
        "victim_id": victim["VictimMasterID"],
    })

    # ---------- write ----------
    outputs = {
        "districts": districts_out,
        "police_stations": stations_out,
        "socio_economic_profiles": socio_out,
        "cases": cases_out,
        "offenders": offenders_out,
        "case_offenders": case_off_out,
        "victims": victims_out,
        "case_victims": case_vic_out,
    }
    print("ETL: official ERD -> analytics format")
    for name, df in outputs.items():
        df.to_csv(BASE / f"{name}.csv", index=False)
        print(f"  {name:28s} {len(df):6d} rows")
    print("Done. Analytics CSVs written to", BASE)


if __name__ == "__main__":
    main()
