"""Cached DataFrame access for analytics modules.

Analytics functions are pure (DataFrame in -> dict out); this module is the
only bridge between the DB and that layer. Cache invalidates on row-count
change — fine for a read-mostly prototype.
"""
from __future__ import annotations

import pandas as pd
from sqlalchemy import text

from app.core.database import engine

_cache: dict[str, pd.DataFrame] = {}
_counts: dict[str, int] = {}

_QUERIES = {
    "cases": "SELECT * FROM cases",
    "districts": "SELECT * FROM districts",
    "offenders": "SELECT * FROM offenders",
    "case_offenders": "SELECT * FROM case_offenders",
    "socio": "SELECT * FROM socio_economic_profiles",
}


def frame(name: str) -> pd.DataFrame:
    table = "socio_economic_profiles" if name == "socio" else name
    with engine.connect() as conn:
        n = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
    if _counts.get(name) != n:
        _cache[name] = pd.read_sql(_QUERIES[name], engine)
        _counts[name] = n
    return _cache[name]
