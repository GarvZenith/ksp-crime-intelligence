"""
Official ERD-format Data Generator — KSP Crime Intelligence Platform
====================================================================
Generates synthetic data in the *official Karnataka Police FIR schema*
(Police_FIR_ER_Diagram.pdf): CaseMaster, Accused, Victim, ArrestSurrender,
ActSectionAssociation, CrimeHead/SubHead, Unit, Employee, lookups, etc.

Design:
  - Same world-building primitives as generate_data.py (districts, crime types,
    gangs, MO tags, hotspots) are REUSED via import, so the embedded patterns
    (hotspots, gangs, cyber spike, repeat offenders) are identical.
  - Output = data/erd/*.csv in the official schema.
  - A few "companion" files (prefixed with _) carry analytical attributes the
    base OLTP ERD does not model (severity 1-5, MO tags, socio-economic
    indicators, global offender identity). These are clearly separated — the
    analytics layer augments the OLTP schema, exactly like a real deployment.

  etl_erd_to_analytics.py then converts data/erd/* -> data/*.csv which the
  backend seeds from. So the OFFICIAL schema is the source of truth.

Usage:  python scripts/generate_erd_data.py [--cases 5000] [--seed 42]
"""
from __future__ import annotations

import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# Reuse the SAME world primitives as the native generator (import is side-effect free)
from generate_data import (
    CRIME_TYPES, DESC_TEMPLATES, DISTRICTS, GANGS, HOTSPOT_SPECS, ITEMS, MO_TAGS,
    PLACES, STATION_SUFFIXES, WEAPONS, km_jitter, make_name, pick_hour,
)

ERD_DIR = Path(__file__).resolve().parent.parent / "data" / "erd"

# ---------------------------------------------------------------------------
# Lookup definitions (official ERD master tables)
# ---------------------------------------------------------------------------
CASE_CATEGORIES = [  # CaseCategoryID, code digit, LookupValue
    (1, "1", "FIR"), (2, "3", "UDR"), (3, "8", "Zero FIR"), (4, "4", "PAR"),
]
GRAVITY = [(1, "Heinous"), (2, "Non-Heinous")]
CASE_STATUS = [
    (1, "Under Investigation"), (2, "Charge Sheeted"), (3, "Closed"), (4, "Pending Trial"),
]
UNIT_TYPES = [(1, "Police Station", "City", 3), (2, "Circle Office", "District", 2)]
RANKS = [(1, "DGP", 1), (2, "SP", 2), (3, "DSP", 3), (4, "Inspector", 4),
         (5, "Sub-Inspector", 5), (6, "Head Constable", 6), (7, "Constable", 7)]
DESIGNATIONS = [(1, "SHO"), (2, "Investigating Officer"), (3, "Duty Officer")]

# crime_type -> (CrimeHead group, IPC/other act, section, section desc, gravity)
CRIME_MAP = {
    "Theft":           ("Crimes Against Property", "IPC", "379", "Theft", 2),
    "Burglary":        ("Crimes Against Property", "IPC", "457", "House-breaking", 2),
    "Vehicle Theft":   ("Crimes Against Property", "IPC", "379", "Theft of vehicle", 2),
    "Chain Snatching": ("Crimes Against Property", "IPC", "356", "Snatching", 2),
    "Robbery":         ("Crimes Against Property", "IPC", "392", "Robbery", 1),
    "Assault":         ("Crimes Against Body",     "IPC", "323", "Voluntarily causing hurt", 2),
    "Cybercrime":      ("Economic Offences",       "IT Act", "66D", "Cheating by personation (computer)", 2),
    "Fraud":           ("Economic Offences",       "IPC", "420", "Cheating", 2),
    "Drug Offense":    ("Special & Local Laws",    "NDPS", "20", "Possession/sale of contraband", 1),
    "Extortion":       ("Crimes Against Property", "IPC", "384", "Extortion", 1),
    "Kidnapping":      ("Crimes Against Body",     "IPC", "363", "Kidnapping", 1),
    "Murder":          ("Crimes Against Body",     "IPC", "302", "Murder", 1),
}
CRIME_HEADS = sorted({v[0] for v in CRIME_MAP.values()})
ACTS = sorted({(v[1]) for v in CRIME_MAP.values()})
ACT_FULL = {"IPC": "Indian Penal Code, 1860", "IT Act": "Information Technology Act, 2000",
            "NDPS": "Narcotic Drugs and Psychotropic Substances Act, 1985"}

# socio-economic indicators per district (companion — not in base ERD)
# unemployment drives property-crime weighting (same as native), so correlation holds.


def dump(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  {path.name:34s} {len(rows):6d} rows")


def generate(n_cases: int, seed: int) -> None:
    rng = random.Random(seed)
    ERD_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime(2026, 7, 15)
    start = now - timedelta(days=730)

    # ---------- State / District (+ companion profile) ----------
    state_rows = [dict(StateID=1, StateName="Karnataka", NationalityID=1, Active=1)]
    district_rows, profile_rows = [], []
    for i, (name, region, lat, lon, pop, urb) in enumerate(DISTRICTS, 1):
        district_rows.append(dict(DistrictID=i, DistrictName=name, StateID=1, Active=1))
        unemployment = round(rng.uniform(2.5, 9.5), 2)
        profile_rows.append(dict(
            DistrictID=i, region=region, latitude=lat, longitude=lon, population=pop,
            urbanization_index=urb, unemployment_rate=unemployment,
            literacy_rate=round(rng.uniform(62, 89), 1),
            per_capita_income=int(rng.uniform(90_000, 350_000) * (0.7 + urb)),
            population_density=int(pop / rng.uniform(1500, 9000)),
        ))

    # ---------- Unit (police stations) ----------
    unit_type_rows = [dict(UnitTypeID=t[0], UnitTypeName=t[1], CityDistState=t[2],
                           Hierarchy=t[3], Active=1) for t in UNIT_TYPES]
    unit_rows = []
    uid = 0
    stations_by_district: dict[int, list[int]] = {}
    for d in district_rows:
        prof = profile_rows[d["DistrictID"] - 1]
        n_st = 8 if prof["urbanization_index"] > 0.8 else rng.randint(3, 6)
        for sfx in rng.sample(STATION_SUFFIXES, n_st):
            uid += 1
            unit_rows.append(dict(
                UnitID=uid, UnitName=f"{d['DistrictName'].split('-')[0].split()[0]} {sfx}",
                TypeID=1, ParentUnit=0, NationalityID=1, StateID=1,
                DistrictID=d["DistrictID"], Active=1))
            stations_by_district.setdefault(d["DistrictID"], []).append(uid)

    # ---------- Rank / Designation / Employee ----------
    rank_rows = [dict(RankID=r[0], RankName=r[1], Hierarchy=r[2], Active=1) for r in RANKS]
    desig_rows = [dict(DesignationID=x[0], DesignationName=x[1], Active=1, SortOrder=x[0])
                  for x in DESIGNATIONS]
    employee_rows = []
    emp_by_station: dict[int, list[int]] = {}
    eid = 0
    for u in unit_rows:
        for _ in range(rng.randint(2, 4)):
            eid += 1
            g = "F" if rng.random() < 0.15 else "M"
            employee_rows.append(dict(
                EmployeeID=eid, DistrictID=u["DistrictID"], UnitID=u["UnitID"],
                RankID=rng.randint(4, 7), DesignationID=rng.choice([1, 2, 3]),
                KGID=f"KG{rng.randint(100000, 999999)}",
                FirstName=make_name(rng, g).split()[0],
                EmployeeDOB=(start - timedelta(days=rng.randint(8000, 16000))).date().isoformat(),
                GenderID=1 if g == "M" else 2, BloodGroupID=rng.randint(1, 8),
                PhysicallyChallenged=0,
                AppointmentDate=(start - timedelta(days=rng.randint(400, 5000))).date().isoformat()))
            emp_by_station.setdefault(u["UnitID"], []).append(eid)

    # ---------- Crime heads / sub-heads ----------
    head_id = {h: i + 1 for i, h in enumerate(CRIME_HEADS)}
    crimehead_rows = [dict(CrimeHeadID=i, CrimeGroupName=h, Active=1) for h, i in head_id.items()]
    subhead_rows, subhead_id = [], {}
    for i, ct in enumerate([c[0] for c in CRIME_TYPES], 1):
        subhead_id[ct] = i
        subhead_rows.append(dict(CrimeSubHeadID=i, CrimeHeadID=head_id[CRIME_MAP[ct][0]],
                                 CrimeHeadName=ct, SeqID=i))

    # ---------- Acts / Sections / mapping ----------
    act_rows = [dict(ActCode=a, ActDescription=ACT_FULL[a], ShortName=a, Active=1) for a in ACTS]
    section_seen, section_rows = set(), []
    for ct, (_, act, sec, secdesc, _) in CRIME_MAP.items():
        if (act, sec) not in section_seen:
            section_seen.add((act, sec))
            section_rows.append(dict(ActCode=act, SectionCode=sec,
                                     SectionDescription=secdesc, Active=1))

    casecat_rows = [dict(CaseCategoryID=c[0], LookupValue=c[2]) for c in CASE_CATEGORIES]
    gravity_rows = [dict(GravityOffenceID=g[0], LookupValue=g[1]) for g in GRAVITY]
    status_rows = [dict(CaseStatusID=s[0], CaseStatusName=s[1]) for s in CASE_STATUS]

    # ---------- Offenders (global identity) ----------
    n_off = max(400, n_cases // 6)
    offenders = []
    for i in range(1, n_off + 1):
        gender = "F" if rng.random() < 0.08 else "M"
        home = rng.randint(1, len(DISTRICTS))
        offenders.append(dict(offender_id=i, name=make_name(rng, gender),
                              age=rng.randint(18, 55), gender=gender,
                              home_district_id=home, known_gang="", mo_signature="",
                              first_arrest_date=(start + timedelta(days=rng.randint(0, 500))).date().isoformat()))
    gang_members: dict[str, list[int]] = {}
    pool = list(range(1, n_off + 1)); rng.shuffle(pool); idx = 0
    dname_to_id = {d["DistrictName"]: d["DistrictID"] for d in district_rows}
    for gname, gdist, gtags in GANGS:
        size = rng.randint(5, 8)
        members = pool[idx:idx + size]; idx += size
        gang_members[gname] = members
        for m in members:
            offenders[m - 1]["known_gang"] = gname
            offenders[m - 1]["home_district_id"] = dname_to_id[gdist]
    repeat_ids = rng.sample([o["offender_id"] for o in offenders if not o["known_gang"]],
                            int(n_off * 0.15))
    for oid in repeat_ids:
        ctype = rng.choice([c[0] for c in CRIME_TYPES[:6]])
        offenders[oid - 1]["mo_signature"] = f"{ctype}:{','.join(rng.sample(MO_TAGS[ctype], 2))}"

    # ---------- Cases (CaseMaster) + children ----------
    crime_names = [c[0] for c in CRIME_TYPES]
    crime_weights = [c[1] for c in CRIME_TYPES]
    crime_info = {c[0]: c for c in CRIME_TYPES}
    dist_weights = [profile_rows[d["DistrictID"] - 1]["population"]
                    * (0.4 + profile_rows[d["DistrictID"] - 1]["urbanization_index"])
                    for d in district_rows]

    casemaster_rows, case_ext_rows = [], []
    accused_rows, victim_rows, arrest_rows, chargesheet_rows = [], [], [], []
    actsection_rows, occurrence_rows = [], []
    accused_map_rows = []  # AccusedMasterID -> offender_id (companion)
    serial_counter: dict[tuple, int] = {}
    acc_id = vic_id = arr_id = cs_id = 0

    for cid in range(1, n_cases + 1):
        # date + cyber spike (identical logic to native)
        if rng.random() < 0.07:
            occurred = now - timedelta(days=rng.randint(0, 60))
            ctype = "Cybercrime" if rng.random() < 0.55 else rng.choices(crime_names, crime_weights)[0]
        else:
            occurred = start + timedelta(days=rng.randint(0, 729))
            ctype = rng.choices(crime_names, crime_weights)[0]

        is_prop = crime_info[ctype][4]
        if is_prop:
            w = [dw * (0.6 + profile_rows[i]["unemployment_rate"] / 10)
                 for i, dw in enumerate(dist_weights)]
        else:
            w = dist_weights
        di = rng.choices(range(len(district_rows)), w)[0]
        d = district_rows[di]; prof = profile_rows[di]
        did = d["DistrictID"]

        # location (hotspot or scattered)
        lat = lon = None
        for dlat, dlon, radius, types in HOTSPOT_SPECS.get(d["DistrictName"], []):
            if ctype in types and rng.random() < 0.65:
                lat, lon = km_jitter(rng, prof["latitude"] + dlat, prof["longitude"] + dlon, radius)
                break
        if lat is None:
            lat, lon = km_jitter(rng, prof["latitude"], prof["longitude"], 15)

        hour = pick_hour(rng, crime_info[ctype][3])
        occurred = occurred.replace(hour=hour, minute=rng.randint(0, 59))
        reported = occurred + timedelta(hours=rng.randint(1, 48))
        tags = rng.sample(MO_TAGS[ctype], min(2, len(MO_TAGS[ctype])))

        sev_lo, sev_hi = crime_info[ctype][2]
        severity = rng.randint(sev_lo, sev_hi)
        value = int(rng.lognormvariate(10.2, 1.0)) if is_prop or ctype in ("Cybercrime", "Fraud", "Extortion") else 0
        station = rng.choice(stations_by_district[did])
        officer = rng.choice(emp_by_station.get(station, [1]))
        _, act, sec, _, gravity = CRIME_MAP[ctype]
        cat = 1  # FIR
        age_days = (now - occurred).days
        status_id = 1 if age_days < 30 else rng.choices([1, 2, 3, 4], [0.35, 0.3, 0.2, 0.15])[0]

        # Official CrimeNo: 1 cat + 4 district + 4 unit + 4 year + 5 serial
        key = (station, cat, occurred.year)
        serial_counter[key] = serial_counter.get(key, 0) + 1
        crime_no = (f"{CASE_CATEGORIES[cat-1][1]}{did:04d}{station:04d}"
                    f"{occurred.year}{serial_counter[key]:05d}")
        case_no = f"{occurred.year}{serial_counter[key]:05d}"

        desc = DESC_TEMPLATES[ctype].format(
            item=rng.choice(ITEMS), place=rng.choice(PLACES),
            mo1=tags[0], mo2=tags[-1], value=f"{value:,}" if value else "N/A")

        casemaster_rows.append(dict(
            CaseMasterID=cid, CrimeNo=crime_no, CaseNo=case_no,
            CrimeRegisteredDate=reported.date().isoformat(),
            PolicePersonID=officer, PoliceStationID=station, CaseCategoryID=cat,
            GravityOffenceID=gravity, CrimeMajorHeadID=head_id[CRIME_MAP[ctype][0]],
            CrimeMinorHeadID=subhead_id[ctype], CaseStatusID=status_id, CourtID=0,
            IncidentFromDate=occurred.isoformat(), IncidentToDate=occurred.isoformat(),
            InfoReceivedPSDate=reported.isoformat(),
            latitude=round(lat, 6), longitude=round(lon, 6), BriefFacts=desc))
        occurrence_rows.append(dict(CaseMasterID=cid, IncidentFromDate=occurred.isoformat(),
                                    latitude=round(lat, 6), longitude=round(lon, 6)))
        # companion analytical extension
        case_ext_rows.append(dict(CaseMasterID=cid, crime_type=ctype, severity=severity,
                                  mo_tags=",".join(tags), property_value=value,
                                  weapon_used=rng.choice(WEAPONS.get(ctype, [""])) or "",
                                  status_name=dict(CASE_STATUS)[status_id]))
        actsection_rows.append(dict(CaseMasterID=cid, ActID=act, SectionID=sec,
                                    ActOrderID=1, SectionOrderID=1))
        if status_id == 2:  # charge sheeted
            cs_id += 1
            chargesheet_rows.append(dict(CSID=cs_id, CaseMasterID=cid,
                                         csdate=reported.date().isoformat(), cstype="A",
                                         PolicePersonID=officer))

        # --- accused (from gangs / repeat / random) ---
        chosen: list[int] = []
        gang_hit = next((g for g, gd, gt in GANGS if d["DistrictName"] == gd
                         and any(t in tags for t in gt)), None)
        if gang_hit and rng.random() < 0.5:
            chosen = rng.sample(gang_members[gang_hit], rng.randint(2, 3))
        elif rng.random() < 0.6:
            if repeat_ids and rng.random() < 0.35:
                chosen = [rng.choice(repeat_ids)]
            else:
                chosen = [rng.randint(1, n_off)]
        for pos, oid in enumerate(chosen, 1):
            acc_id += 1
            off = offenders[oid - 1]
            accused_rows.append(dict(AccusedMasterID=acc_id, CaseMasterID=cid,
                                     AccusedName=off["name"], AgeYear=off["age"],
                                     GenderID=off["gender"], PersonID=f"A{pos}"))
            role = rng.choice(["Accused", "Suspect", "Convicted"])
            accused_map_rows.append(dict(AccusedMasterID=acc_id, offender_id=oid, role=role))
            if rng.random() < 0.5:
                arr_id += 1
                arrest_rows.append(dict(ArrestSurrenderID=arr_id, CaseMasterID=cid,
                                        ArrestSurrenderTypeID=1,
                                        ArrestSurrenderDate=reported.date().isoformat(),
                                        ArrestSurrenderStateId=1, ArrestSurrenderDistrictId=did,
                                        PoliceStationID=station, IOID=officer, CourtID=0,
                                        AccusedMasterID=acc_id, IsAccused=1, IsComplainantAccused=0))

        # --- victim ---
        if ctype != "Drug Offense":
            vic_id += 1
            g = "F" if rng.random() < 0.4 else "M"
            victim_rows.append(dict(VictimMasterID=vic_id, CaseMasterID=cid,
                                    VictimName=make_name(rng, g), AgeYear=rng.randint(16, 75),
                                    GenderID=g, VictimPolice=0))

    # ---------- write everything ----------
    print("Generating OFFICIAL ERD datasets ->", ERD_DIR)
    dump(ERD_DIR / "State.csv", state_rows)
    dump(ERD_DIR / "District.csv", district_rows)
    dump(ERD_DIR / "UnitType.csv", unit_type_rows)
    dump(ERD_DIR / "Unit.csv", unit_rows)
    dump(ERD_DIR / "Rank.csv", rank_rows)
    dump(ERD_DIR / "Designation.csv", desig_rows)
    dump(ERD_DIR / "Employee.csv", employee_rows)
    dump(ERD_DIR / "CrimeHead.csv", crimehead_rows)
    dump(ERD_DIR / "CrimeSubHead.csv", subhead_rows)
    dump(ERD_DIR / "CaseCategory.csv", casecat_rows)
    dump(ERD_DIR / "GravityOffence.csv", gravity_rows)
    dump(ERD_DIR / "CaseStatusMaster.csv", status_rows)
    dump(ERD_DIR / "Act.csv", act_rows)
    dump(ERD_DIR / "Section.csv", section_rows)
    dump(ERD_DIR / "ActSectionAssociation.csv", actsection_rows)
    dump(ERD_DIR / "CaseMaster.csv", casemaster_rows)
    dump(ERD_DIR / "Inv_OccuranceTime.csv", occurrence_rows)
    dump(ERD_DIR / "Accused.csv", accused_rows)
    dump(ERD_DIR / "Victim.csv", victim_rows)
    dump(ERD_DIR / "ArrestSurrender.csv", arrest_rows)
    dump(ERD_DIR / "ChargesheetDetails.csv", chargesheet_rows)
    # companion (analytics augmentation, clearly separated)
    dump(ERD_DIR / "_district_profile.csv", profile_rows)
    dump(ERD_DIR / "_case_analytics_ext.csv", case_ext_rows)
    dump(ERD_DIR / "_accused_offender_map.csv", accused_map_rows)
    dump(ERD_DIR / "_offender_master.csv", offenders)
    print("Done. Seed =", seed)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    generate(args.cases, args.seed)
