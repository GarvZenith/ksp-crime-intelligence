"""Self-seeding bootstrap for cloud deployment (Catalyst AppSail).

AppSail instances start with a fresh ephemeral disk, so the SQLite file may not
exist when the container spawns. On startup we therefore:
  1. create the schema if missing
  2. load the bundled CSVs (data/*.csv) if the DB is empty
  3. generate the alert feed so the demo is populated immediately

Local development is unaffected — if the DB already has rows, this is a no-op.
"""
from __future__ import annotations

import pandas as pd
from sqlalchemy import inspect, select, func

from app.core.config import DATA_DIR
from app.core.database import Base, SessionLocal, engine
from app.models import entities  # noqa: F401  (registers models)

# (csv name, table name, date columns)
_TABLES = [
    ("districts", "districts", None),
    ("police_stations", "police_stations", None),
    ("socio_economic_profiles", "socio_economic_profiles", None),
    ("offenders", "offenders", None),
    ("victims", "victims", None),
    ("cases", "cases", ["occurred_at", "reported_at"]),
    ("case_offenders", "case_offenders", None),
    ("case_victims", "case_victims", None),
]
_DROP_COLS = {"cases": ["is_hotspot_seed", "is_anomaly_seed"]}


def ensure_users() -> int:
    """Create the police accounts if none exist (idempotent).

    Deployed instances start with an empty DB, so without this nobody could sign
    in. Password comes from KSP_DEMO_PASSWORD — production deployments set it,
    or switch to Catalyst Authentication (KSP_AUTH_PROVIDER=catalyst).
    """
    import os

    from app.core.security import hash_password

    accounts = [
        ("scrb.admin", "Dr. Anitha Rao", "SCRB_ADMIN", "IGP, SCRB", None, None),
        ("blr.sp", "Vikram Shetty", "DISTRICT_SP", "SP, Bengaluru City", 1, None),
        ("mys.sp", "Ramesh Gowda", "DISTRICT_SP", "SP, Mysuru", 3, None),
        ("blr.sho", "Kavitha Naik", "SHO", "Inspector, SHO", 1, 1),
    ]
    password = os.getenv("KSP_DEMO_PASSWORD", "ksp@2026")
    created = 0
    with SessionLocal() as db:
        if db.scalar(select(func.count(entities.User.id))):
            return 0
        for username, name, role, rank, did, sid in accounts:
            db.add(entities.User(
                username=username, full_name=name, role=role, rank=rank,
                district_id=did, station_id=sid,
                password_hash=hash_password(password), is_active=True))
            created += 1
        db.commit()
    return created


def ensure_alerts() -> int:
    """Generate the alert feed if it is empty (idempotent).

    Alerts are derived from spikes/anomalies, so they can always be recomputed.
    Without this the Alert Center is blank whenever the DB was seeded outside
    this bootstrap (e.g. via scripts/seed_db.py).
    """
    try:
        with SessionLocal() as db:
            if db.scalar(select(func.count(entities.Alert.id))):
                return 0
        from app.services.alert_engine import refresh_alerts
        with SessionLocal() as db:
            return int(refresh_alerts(db).get("alerts_created", 0))
    except Exception as exc:  # noqa: BLE001 — alerts kabhi startup block na karein
        print(f"[startup] alert generation skipped: {exc}")
        return 0


def ensure_seeded() -> dict:
    """Idempotent: seeds only when the database is empty."""
    Base.metadata.create_all(engine)

    if not inspect(engine).has_table("cases"):
        return {"seeded": False, "reason": "schema missing"}

    # Accounts pehle — kyunki cases already seeded ho sakte hain (local dev),
    # lekin phir bhi login accounts chahiye.
    users_created = ensure_users()

    with SessionLocal() as db:
        existing = db.scalar(select(func.count(entities.Case.id))) or 0
    if existing:
        # Cases pehle se hain (local dev / restart) — lekin alerts khali ho
        # sakte hain, isliye unhe yahan generate karo warna Alert Center blank.
        return {"seeded": False, "cases": existing, "users_created": users_created,
                "alerts": ensure_alerts()}

    for csv_name, table, date_cols in _TABLES:
        path = DATA_DIR / f"{csv_name}.csv"
        if not path.exists():
            return {"seeded": False, "reason": f"missing {path.name}"}
        df = pd.read_csv(path, parse_dates=date_cols or [])
        df = df.drop(columns=[c for c in _DROP_COLS.get(table, []) if c in df.columns])
        df.to_sql(table, engine, if_exists="append", index=False)

    alerts_created = ensure_alerts()

    with SessionLocal() as db:
        n = db.scalar(select(func.count(entities.Case.id))) or 0
    return {"seeded": True, "cases": n, "users_created": users_created,
            "alerts": alerts_created}
