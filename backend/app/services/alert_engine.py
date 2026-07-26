"""Alert engine — converts detected spikes/anomalies into persisted alerts.

Runs on demand (POST /alerts/refresh) or at startup. Idempotent: clears
active auto-generated alerts and regenerates from current data.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.analytics.anomaly import detect_anomalies
from app.analytics.trends import detect_spikes
from app.models.entities import Alert
from app.services.data_loader import frame


def refresh_alerts(db: Session) -> dict:
    cases, districts = frame("cases"), frame("districts")

    db.query(Alert).delete()

    created = 0
    for s in detect_spikes(cases, districts):
        db.add(Alert(
            type="SPIKE", district_id=s["district_id"], crime_type=s["crime_type"],
            severity=s["severity"],
            message=(f"{s['crime_type']} spike in {s['district']}: {s['current_30d']} incidents "
                     f"in 30 days vs avg {s['historical_avg_30d']} ({s['ratio']}x, z={s['z_score']})"),
        ))
        created += 1

    for a in detect_anomalies(cases, top_k=10):
        if a["anomaly_score"] < 0.45:
            continue
        db.add(Alert(
            type="ANOMALY", district_id=a["district_id"], crime_type=a["crime_type"],
            severity="MEDIUM",
            message=f"Anomalous case {a['fir_number']}: " + "; ".join(a["reasons"][:2]),
        ))
        created += 1

    db.commit()
    return {"alerts_created": created}
