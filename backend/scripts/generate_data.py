"""
Synthetic Crime Dataset Generator — KSP Crime Intelligence Platform
====================================================================
Generates realistic Karnataka crime data with EMBEDDED PATTERNS so that
downstream analytics (hotspots, networks, trends, anomalies) have real
signal to discover during the demo:

  1. Spatial hotspot clusters in major cities
  2. Temporal patterns per crime type (night burglaries, etc.)
  3. Repeat offenders with consistent MO signatures
  4. Criminal gangs (co-offending -> network graph clusters)
  5. Cybercrime spike in the last 60 days (alert engine demo)
  6. Anomalous incidents (deviating MO/time/location)
  7. Socio-economic correlation (unemployment ~ property crime)

Output: CSV files in backend/data/
Usage:  python scripts/generate_data.py [--cases 5000] [--seed 42]

Deterministic (seeded) so both team members get identical data.
"""

from __future__ import annotations

import argparse
import csv
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# ---------------------------------------------------------------------------
# Reference data — 20 real Karnataka districts (approx centroids)
# ---------------------------------------------------------------------------
# name, region, lat, lon, population, urbanization_index
DISTRICTS = [
    ("Bengaluru City",   "Bengaluru Division", 12.9716, 77.5946, 9_621_551, 0.95),
    ("Bengaluru Rural",  "Bengaluru Division", 13.2846, 77.6100,   990_923, 0.45),
    ("Mysuru",           "Mysuru Division",    12.2958, 76.6394, 3_001_127, 0.62),
    ("Mangaluru",        "Mysuru Division",    12.9141, 74.8560, 2_089_649, 0.58),
    ("Hubballi-Dharwad", "Belagavi Division",  15.3647, 75.1240, 1_847_023, 0.57),
    ("Belagavi",         "Belagavi Division",  15.8497, 74.4977, 4_779_661, 0.40),
    ("Kalaburagi",       "Kalaburagi Division",17.3297, 76.8343, 2_566_326, 0.38),
    ("Ballari",          "Kalaburagi Division",15.1394, 76.9214, 2_452_595, 0.42),
    ("Shivamogga",       "Belagavi Division",  13.9299, 75.5681, 1_752_753, 0.44),
    ("Tumakuru",         "Bengaluru Division", 13.3379, 77.1173, 2_678_980, 0.41),
    ("Vijayapura",       "Belagavi Division",  16.8302, 75.7100, 2_177_331, 0.35),
    ("Davanagere",       "Belagavi Division",  14.4644, 75.9218, 1_945_497, 0.43),
    ("Udupi",            "Mysuru Division",    13.3409, 74.7421, 1_177_361, 0.48),
    ("Hassan",           "Mysuru Division",    13.0068, 76.0996, 1_776_421, 0.36),
    ("Mandya",           "Mysuru Division",    12.5218, 76.8951, 1_805_769, 0.34),
    ("Raichur",          "Kalaburagi Division",16.2120, 77.3439, 1_928_812, 0.30),
    ("Bidar",            "Kalaburagi Division",17.9104, 77.5199, 1_703_300, 0.32),
    ("Chitradurga",      "Bengaluru Division", 14.2251, 76.3980, 1_659_456, 0.33),
    ("Kolar",            "Bengaluru Division", 13.1357, 78.1326, 1_536_401, 0.37),
    ("Dakshina Kannada", "Mysuru Division",    12.8438, 75.2479, 2_083_625, 0.52),
]

CRIME_TYPES = [
    # (type, base_weight, severity_range, night_bias, property_crime)
    ("Theft",           0.20, (1, 3), 0.35, True),
    ("Burglary",        0.12, (2, 4), 0.80, True),
    ("Vehicle Theft",   0.10, (2, 3), 0.70, True),
    ("Chain Snatching", 0.07, (2, 3), 0.15, True),
    ("Robbery",         0.07, (3, 4), 0.60, True),
    ("Assault",         0.12, (2, 4), 0.50, False),
    ("Cybercrime",      0.09, (2, 4), 0.30, False),
    ("Fraud",           0.08, (2, 4), 0.20, False),
    ("Drug Offense",    0.06, (3, 4), 0.55, False),
    ("Extortion",       0.04, (3, 4), 0.40, False),
    ("Kidnapping",      0.03, (4, 5), 0.45, False),
    ("Murder",          0.02, (5, 5), 0.60, False),
]

MO_TAGS = {
    "Theft":           ["pickpocket", "shop-lifting", "bag-lifting", "distraction", "crowd", "market-area"],
    "Burglary":        ["lock-breaking", "night-entry", "gas-cutter", "rear-entry", "vacant-house", "terrace-entry"],
    "Vehicle Theft":   ["two-wheeler", "four-wheeler", "duplicate-key", "parking-lot", "master-key", "towing"],
    "Chain Snatching": ["two-wheeler", "pillion-rider", "morning-walk", "helmet-worn", "isolated-street"],
    "Robbery":         ["knife-point", "gun-point", "highway", "gang-of-3", "atm-area", "late-night"],
    "Assault":         ["road-rage", "dispute", "group-attack", "blunt-weapon", "personal-enmity"],
    "Cybercrime":      ["phishing", "otp-fraud", "fake-loan-app", "upi-fraud", "sextortion", "job-scam", "investment-scam"],
    "Fraud":           ["forged-documents", "ponzi", "land-fraud", "cheque-bounce", "fake-identity"],
    "Drug Offense":    ["peddling", "possession", "synthetic", "ganja", "campus-area"],
    "Extortion":       ["hafta", "threat-call", "business-target", "protection-money"],
    "Kidnapping":      ["ransom", "minor", "vehicle-used", "known-person"],
    "Murder":          ["personal-enmity", "property-dispute", "weapon-knife", "weapon-blunt", "premeditated"],
}

WEAPONS = {
    "Robbery": ["Knife", "Country Pistol", "Iron Rod", None],
    "Assault": ["Wooden Stick", "Iron Rod", "Knife", None],
    "Murder": ["Knife", "Country Pistol", "Iron Rod", "Rope"],
    "Kidnapping": ["Knife", None, None],
}

DESC_TEMPLATES = {
    "Theft":           "Complainant reported {item} stolen at {place}. Suspect used {mo1} technique in a {mo2} setting. Estimated value Rs. {value}.",
    "Burglary":        "House break-in at {place}. Entry through {mo1}, occurred during {mo2}. Stolen: {item} worth Rs. {value}.",
    "Vehicle Theft":   "{item} stolen from {place}. Suspect used {mo1} method. Vehicle was parked in {mo2} area.",
    "Chain Snatching": "Gold chain snatched from victim at {place}. Two accused on {mo1}, {mo2}. Value Rs. {value}.",
    "Robbery":         "Armed robbery at {place}. Accused threatened victim at {mo1}, escaped with {item} worth Rs. {value}. Pattern: {mo2}.",
    "Assault":         "Physical assault at {place} arising from {mo1}. Victim sustained injuries, {mo2} involved.",
    "Cybercrime":      "Victim defrauded via {mo1} scheme. Contacted through {mo2}, lost Rs. {value}. Digital evidence collected.",
    "Fraud":           "Fraud involving {mo1} at {place}. Victim induced to transfer Rs. {value}. Method: {mo2}.",
    "Drug Offense":    "Seizure of contraband near {place}. Accused involved in {mo1}, substance type: {mo2}.",
    "Extortion":       "Extortion demand from business owner at {place} via {mo1}. Amount demanded Rs. {value}. Pattern: {mo2}.",
    "Kidnapping":      "Person reported missing from {place}. Investigation indicates {mo1}, {mo2} suspected.",
    "Murder":          "Homicide at {place}. Cause linked to {mo1}. Weapon: {mo2}. Investigation ongoing.",
}

PLACES = ["market area", "residential layout", "bus stand", "railway station vicinity", "tech park zone",
          "old city area", "highway stretch", "commercial complex", "apartment complex", "industrial area"]
ITEMS = ["mobile phone", "gold ornaments", "cash", "laptop", "two-wheeler", "four-wheeler", "documents and cash"]

FIRST_NAMES_M = ["Ravi", "Suresh", "Manju", "Prakash", "Kiran", "Santosh", "Mahesh", "Venkatesh", "Raju", "Harish",
                 "Nagesh", "Umesh", "Girish", "Lokesh", "Shankar", "Basavaraj", "Siddappa", "Mallikarjun", "Anand", "Vijay"]
FIRST_NAMES_F = ["Lakshmi", "Manjula", "Savitha", "Rekha", "Geetha", "Sunitha", "Shobha", "Padma", "Asha", "Kavitha"]
LAST_NAMES = ["Kumar", "Gowda", "Reddy", "Shetty", "Rao", "Naik", "Patil", "Hegde", "Achar", "Swamy", "Murthy", "Setty"]

GANGS = [
    ("Silk Board Gang", "Bengaluru City", ["two-wheeler", "chain-snatching"]),
    ("Highway 48 Network", "Tumakuru", ["highway", "robbery"]),
    ("Old City Syndicate", "Kalaburagi", ["extortion", "hafta"]),
    ("Cyber Cell X", "Bengaluru City", ["upi-fraud", "phishing"]),
    ("Port Road Cartel", "Mangaluru", ["peddling", "synthetic"]),
]

# Hotspot cluster offsets (lat, lon, radius_km) relative to district centroid
HOTSPOT_SPECS = {
    "Bengaluru City": [(0.045, 0.065, 1.2, ["Theft", "Vehicle Theft"]),      # tech corridor east
                       (-0.03, -0.02, 1.0, ["Burglary", "Chain Snatching"]), # south residential
                       (0.01, 0.01, 0.8, ["Robbery", "Assault"])],           # central
    "Mysuru":        [(0.02, 0.015, 0.9, ["Theft", "Chain Snatching"])],
    "Mangaluru":     [(0.015, 0.02, 0.8, ["Drug Offense", "Assault"])],
    "Hubballi-Dharwad": [(0.02, -0.015, 0.9, ["Vehicle Theft", "Burglary"])],
    "Kalaburagi":    [(-0.015, 0.02, 0.9, ["Extortion", "Assault"])],
}

STATION_SUFFIXES = ["Town PS", "Rural PS", "Traffic PS", "East PS", "West PS", "North PS", "South PS",
                    "Market PS", "Extension PS", "Camp PS", "Gandhi Nagar PS", "MG Road PS"]


def km_jitter(rng: random.Random, lat: float, lon: float, radius_km: float) -> tuple[float, float]:
    """Uniform point within radius_km of (lat, lon). 1 deg lat ~ 111 km."""
    r = radius_km * math.sqrt(rng.random()) / 111.0
    theta = rng.random() * 2 * math.pi
    return lat + r * math.cos(theta), lon + r * math.sin(theta) / math.cos(math.radians(lat))


def pick_hour(rng: random.Random, night_bias: float) -> int:
    """Crime-type-specific time-of-day distribution."""
    if rng.random() < night_bias:
        return rng.choice([22, 23, 0, 1, 2, 3, 4])  # night
    return int(min(21, max(6, rng.gauss(14, 4))))    # daytime spread


def make_name(rng: random.Random, gender: str) -> str:
    first = rng.choice(FIRST_NAMES_F if gender == "F" else FIRST_NAMES_M)
    return f"{first} {rng.choice(LAST_NAMES)}"


def generate(n_cases: int, seed: int) -> None:
    rng = random.Random(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime(2026, 7, 15)
    start = now - timedelta(days=730)  # 24 months history

    # ---- districts ----
    districts = []
    for i, (name, region, lat, lon, pop, urb) in enumerate(DISTRICTS, 1):
        districts.append(dict(id=i, name=name, region=region, lat=lat, lon=lon,
                              population=pop, urbanization_index=urb))
    dist_by_name = {d["name"]: d for d in districts}

    # ---- socio-economic profiles (unemployment correlated w/ property crime later) ----
    socio = []
    for d in districts:
        unemployment = round(rng.uniform(2.5, 9.5), 2)
        socio.append(dict(
            district_id=d["id"],
            literacy_rate=round(rng.uniform(62, 89), 1),
            unemployment_rate=unemployment,
            per_capita_income=int(rng.uniform(90_000, 350_000) * (0.7 + d["urbanization_index"])),
            population_density=int(d["population"] / rng.uniform(1500, 9000)),
            police_stations_count=0,  # filled below
        ))
        d["_unemployment"] = unemployment

    # ---- police stations ----
    stations = []
    sid = 0
    for d in districts:
        n_st = 8 if d["urbanization_index"] > 0.8 else rng.randint(3, 6)
        suffixes = rng.sample(STATION_SUFFIXES, n_st)
        for sfx in suffixes:
            sid += 1
            slat, slon = km_jitter(rng, d["lat"], d["lon"], 12)
            stations.append(dict(id=sid, district_id=d["id"],
                                 name=f"{d['name'].split('-')[0].split()[0]} {sfx}",
                                 lat=round(slat, 6), lon=round(slon, 6)))
        socio[d["id"] - 1]["police_stations_count"] = n_st
    stations_by_district: dict[int, list] = {}
    for s in stations:
        stations_by_district.setdefault(s["district_id"], []).append(s)

    # ---- offenders ----
    n_off = max(400, n_cases // 6)
    offenders = []
    for i in range(1, n_off + 1):
        gender = "F" if rng.random() < 0.08 else "M"
        home = rng.choice(districts)
        offenders.append(dict(
            id=i, name=make_name(rng, gender), age=rng.randint(18, 55), gender=gender,
            home_district_id=home["id"], known_gang="",
            mo_signature="", first_arrest_date=(start + timedelta(days=rng.randint(0, 500))).date().isoformat(),
        ))

    # gang membership: 5 gangs x 5-8 members
    gang_members: dict[str, list[int]] = {}
    pool = list(range(1, n_off + 1))
    rng.shuffle(pool)
    idx = 0
    for gname, gdist, gtags in GANGS:
        size = rng.randint(5, 8)
        members = pool[idx:idx + size]
        idx += size
        gang_members[gname] = members
        for m in members:
            offenders[m - 1]["known_gang"] = gname
            offenders[m - 1]["home_district_id"] = dist_by_name[gdist]["id"]

    # repeat offenders: 15% get consistent MO signature
    repeat_ids = rng.sample([o["id"] for o in offenders if not o["known_gang"]], int(n_off * 0.15))
    for oid in repeat_ids:
        ctype = rng.choice([c[0] for c in CRIME_TYPES[:6]])
        tags = rng.sample(MO_TAGS[ctype], 2)
        offenders[oid - 1]["mo_signature"] = f"{ctype}:{','.join(tags)}"

    # ---- victims ----
    n_vic = int(n_cases * 0.8)
    victims = [dict(id=i, name=make_name(rng, "F" if rng.random() < 0.4 else "M"),
                    age=rng.randint(16, 75), gender="F" if rng.random() < 0.4 else "M")
               for i in range(1, n_vic + 1)]

    # ---- cases ----
    crime_names = [c[0] for c in CRIME_TYPES]
    crime_weights = [c[1] for c in CRIME_TYPES]
    crime_info = {c[0]: c for c in CRIME_TYPES}
    # district weights: population x urbanization, property crime boosted by unemployment
    dist_weights = [d["population"] * (0.4 + d["urbanization_index"]) for d in districts]

    cases, case_offenders, case_victims = [], [], []
    fir_counters: dict[int, int] = {}
    vic_cursor = 1

    for cid in range(1, n_cases + 1):
        # --- pick date; embed cybercrime spike in last 60 days ---
        if rng.random() < 0.07:  # recent-heavy slice for spike
            occurred = now - timedelta(days=rng.randint(0, 60))
            ctype = "Cybercrime" if rng.random() < 0.55 else rng.choices(crime_names, crime_weights)[0]
        else:
            occurred = start + timedelta(days=rng.randint(0, 729))
            ctype = rng.choices(crime_names, crime_weights)[0]

        # --- pick district (property crime skews to high unemployment) ---
        is_prop = crime_info[ctype][4]
        if is_prop:
            w = [dw * (0.6 + d["_unemployment"] / 10) for dw, d in zip(dist_weights, districts)]
        else:
            w = dist_weights
        d = rng.choices(districts, w)[0]

        # --- location: hotspot cluster or scattered ---
        in_hotspot = False
        specs = HOTSPOT_SPECS.get(d["name"], [])
        lat = lon = None
        for dlat, dlon, radius, types in specs:
            if ctype in types and rng.random() < 0.65:
                lat, lon = km_jitter(rng, d["lat"] + dlat, d["lon"] + dlon, radius)
                in_hotspot = True
                break
        if lat is None:
            lat, lon = km_jitter(rng, d["lat"], d["lon"], 15)

        # --- time of day pattern ---
        hour = pick_hour(rng, crime_info[ctype][3])
        occurred = occurred.replace(hour=hour, minute=rng.randint(0, 59))
        reported = occurred + timedelta(hours=rng.randint(1, 48))

        # --- anomaly injection (~1.5%): weird hour + off-pattern MO ---
        is_anomaly = rng.random() < 0.015
        tag_pool = MO_TAGS[ctype]
        if is_anomaly:
            other = rng.choice([t for t in crime_names if t != ctype])
            tags = [rng.choice(MO_TAGS[other]), rng.choice(tag_pool)]
            occurred = occurred.replace(hour=rng.choice([4, 5, 13]))
        else:
            tags = rng.sample(tag_pool, min(2, len(tag_pool)))

        sev_lo, sev_hi = crime_info[ctype][2]
        value = int(rng.lognormvariate(10.2, 1.0)) if is_prop or ctype in ("Cybercrime", "Fraud", "Extortion") else 0
        station = rng.choice(stations_by_district[d["id"]])
        fir_counters[d["id"]] = fir_counters.get(d["id"], 0) + 1
        desc = DESC_TEMPLATES[ctype].format(
            item=rng.choice(ITEMS), place=rng.choice(PLACES),
            mo1=tags[0], mo2=tags[-1], value=f"{value:,}" if value else "N/A")

        weapon = rng.choice(WEAPONS.get(ctype, [None]))
        age_days = (now - occurred).days
        status = ("Open" if age_days < 30 else
                  rng.choices(["Under Investigation", "Chargesheet Filed", "Closed"],
                              [0.4, 0.3, 0.3])[0])

        cases.append(dict(
            id=cid,
            fir_number=f"{fir_counters[d['id']]:04d}/{occurred.year}/{d['name'][:3].upper()}",
            crime_type=ctype, description=desc,
            district_id=d["id"], station_id=station["id"],
            lat=round(lat, 6), lon=round(lon, 6),
            occurred_at=occurred.isoformat(), reported_at=reported.isoformat(),
            status=status, severity=rng.randint(sev_lo, sev_hi),
            weapon_used=weapon or "", property_value=value,
            mo_tags=",".join(tags), is_hotspot_seed=int(in_hotspot), is_anomaly_seed=int(is_anomaly),
        ))

        # --- link offenders ---
        gang_hit = None
        for gname, gdist, gtags in GANGS:
            if d["name"] == gdist and any(t in tags or t in ctype.lower().replace(" ", "-") for t in gtags):
                gang_hit = gname
                break
        if gang_hit and rng.random() < 0.5:
            members = rng.sample(gang_members[gang_hit], rng.randint(2, 3))
            for m in members:
                case_offenders.append(dict(case_id=cid, offender_id=m,
                                           role=rng.choice(["Accused", "Suspect"])))
        elif rng.random() < 0.6:  # solved-ish cases have known offender
            if repeat_ids and rng.random() < 0.35:
                oid = rng.choice(repeat_ids)  # repeat offender reuse
                sig = offenders[oid - 1]["mo_signature"]
                if sig and rng.random() < 0.7:
                    sig_type, sig_tags = sig.split(":")
                    cases[-1]["crime_type"] = sig_type
                    cases[-1]["mo_tags"] = sig_tags
            else:
                oid = rng.randint(1, n_off)
            case_offenders.append(dict(case_id=cid, offender_id=oid,
                                       role=rng.choice(["Accused", "Suspect", "Convicted"])))

        # --- link victims ---
        if ctype != "Drug Offense" and vic_cursor <= n_vic:
            case_victims.append(dict(case_id=cid, victim_id=vic_cursor))
            vic_cursor += 1

    # ---- write CSVs ----
    def dump(name: str, rows: list[dict]) -> None:
        path = DATA_DIR / f"{name}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"  {path.name:32s} {len(rows):6d} rows")

    for d in districts:
        d.pop("_unemployment", None)

    print("Generating datasets ->", DATA_DIR)
    dump("districts", districts)
    dump("police_stations", stations)
    dump("socio_economic_profiles", socio)
    dump("offenders", offenders)
    dump("victims", victims)
    dump("cases", cases)
    dump("case_offenders", case_offenders)
    dump("case_victims", case_victims)
    print("Done. Seed =", seed)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    generate(args.cases, args.seed)
