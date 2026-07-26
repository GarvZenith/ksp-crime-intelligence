"""Seed the database from generated CSVs.

Two data-source formats (dono project mein rehte hain — switch se choose):

    python scripts/seed_db.py                 # default: native (humara format)
    python scripts/seed_db.py --source native # humara analytics format
    python scripts/seed_db.py --source erd     # official ERD -> ETL -> seed

  native : generate_data.py     ne jo data/*.csv banaye, wahi seed
  erd    : generate_erd_data.py -> data/erd/*  (official schema), phir ETL
           usse data/*.csv mein convert karta hai, phir seed

Dono case mein final analytical tables aur backend/frontend same rehte hain.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from app.core.config import DATA_DIR  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.models import entities  # noqa: E402,F401

TABLES = [
    ("districts", "districts", None),
    ("police_stations", "police_stations", None),
    ("socio_economic_profiles", "socio_economic_profiles", None),
    # NOTE: first_arrest_date ko parse NAHI karna — CSV mein already "YYYY-MM-DD"
    # hai; datetime banane par SQLite mein " 00:00:00" ke saath store hota hai
    # jise SQLAlchemy ka Date type read par parse nahi kar pata (500 errors).
    ("offenders", "offenders", None),
    ("victims", "victims", None),
    ("cases", "cases", ["occurred_at", "reported_at"]),
    ("case_offenders", "case_offenders", None),
    ("case_victims", "case_victims", None),
]

# generator-internal ground-truth columns — not part of the schema
DROP_COLS = {"cases": ["is_hotspot_seed", "is_anomaly_seed"]}


def main(source: str = "native") -> None:
    if source == "erd":
        # Official ERD -> analytics format conversion (writes data/*.csv)
        print("Source = ERD (official Karnataka Police FIR schema)")
        sys.path.insert(0, str(Path(__file__).resolve().parent))  # scripts/ on path
        from etl_erd_to_analytics import main as run_etl
        run_etl()
    else:
        print("Source = native (analytics format)")

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    print("Schema created:", engine.url)

    for csv_name, table, date_cols in TABLES:
        path = DATA_DIR / f"{csv_name}.csv"
        if not path.exists():
            raise SystemExit(f"Missing {path} — run generate_data.py first")
        df = pd.read_csv(path, parse_dates=date_cols or [])
        df = df.drop(columns=[c for c in DROP_COLS.get(table, []) if c in df.columns])
        df.to_sql(table, engine, if_exists="append", index=False)
        print(f"  {table:28s} {len(df):6d} rows")

    with SessionLocal() as db:
        n = db.query(entities.Case).count()
    print(f"Seed complete. cases in DB = {n}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["native", "erd"], default="native",
                    help="native = humara format (default) | erd = official ERD schema")
    args = ap.parse_args()
    main(args.source)
