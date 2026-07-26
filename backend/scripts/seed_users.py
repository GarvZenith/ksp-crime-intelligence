"""Seed police user accounts (local auth provider).

Demo accounts cover all three jurisdiction levels so role-based scoping can be
shown live. Passwords come from env vars where set, otherwise a demo default —
production deployments MUST set KSP_DEMO_PASSWORD (or use Catalyst Auth).

Usage: python scripts/seed_users.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.entities import User  # noqa: E402

DEMO_PASSWORD = os.getenv("KSP_DEMO_PASSWORD", "ksp@2026")

# username, full name, role, rank, district_id, station_id
ACCOUNTS = [
    ("scrb.admin",  "Dr. Anitha Rao",     "SCRB_ADMIN",  "IGP, SCRB",        None, None),
    ("blr.sp",      "Vikram Shetty",      "DISTRICT_SP", "SP, Bengaluru City", 1,  None),
    ("mys.sp",      "Ramesh Gowda",       "DISTRICT_SP", "SP, Mysuru",         3,  None),
    ("blr.sho",     "Kavitha Naik",       "SHO",         "Inspector, SHO",     1,  1),
]


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        created = 0
        for username, name, role, rank, did, sid in ACCOUNTS:
            if db.scalar(select(User).where(User.username == username)):
                continue
            db.add(User(username=username, full_name=name, role=role, rank=rank,
                        district_id=did, station_id=sid,
                        password_hash=hash_password(DEMO_PASSWORD), is_active=True))
            created += 1
        db.commit()
        total = db.scalar(select(User).with_only_columns(User.id).limit(1))

    print(f"Seeded {created} new account(s). Existing accounts untouched.")
    print("\nDemo accounts (password: %s):" % DEMO_PASSWORD)
    for username, name, role, rank, did, sid in ACCOUNTS:
        scope = ("State-wide" if role == "SCRB_ADMIN"
                 else f"District {did}" if role == "DISTRICT_SP" else f"Station {sid}")
        print(f"  {username:12s} {role:12s} {scope:16s} {name} ({rank})")
    if DEMO_PASSWORD == "ksp@2026":
        print("\nWARNING: demo password in use. Set KSP_DEMO_PASSWORD before deploying.")


if __name__ == "__main__":
    main()
