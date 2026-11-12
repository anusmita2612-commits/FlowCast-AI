from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Alert


def _load_traffic_frame() -> pd.DataFrame:
    path = settings.RAW_DIR / "traffic_sensor_log.csv"
    frame = pd.read_csv(path)
    frame["timestamp"] = pd.to_datetime(frame["date"].astype(str) + " " + frame["time"], errors="coerce")
    return frame.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)


def evaluate_bottleneck_rule(volume: float, capacity: float) -> bool:
    vc_ratio = volume / max((capacity / 2.0), 1.0)
    return vc_ratio > 0.85


def build_alerts(db: Session | None = None) -> list[dict[str, object]]:
    frame = _load_traffic_frame().dropna(subset=["traffic_volume", "avg_speed", "road_capacity"]).copy()
    latest = frame.sort_values("timestamp").groupby("road_id", as_index=False).tail(1)
    alerts: list[dict[str, object]] = []

    for row in latest.itertuples(index=False):
        vc_ratio = row.traffic_volume / max((row.road_capacity / 2.0), 1.0)
        if vc_ratio <= 0.85:
            continue
        severity = "Severe" if vc_ratio >= 1.0 else "Heavy" if vc_ratio >= 0.8 else "Moderate"
        alerts.append(
            {
                "alert_key": f"A-{row.road_id}",
                "road_id": row.road_id,
                "severity": severity,
                "vc_ratio": round(float(vc_ratio), 3),
                "message": f"{row.road_id} is operating above the recommended corridor threshold.",
                "status": "new",
            }
        )

    if db is None:
        return [{**alert, "id": alert["alert_key"]} for alert in alerts]

    now = datetime.now(timezone.utc)
    current_keys = {str(alert["alert_key"]) for alert in alerts}
    persisted = {item.alert_key: item for item in db.query(Alert).all()}
    for alert in alerts:
        existing = persisted.get(str(alert["alert_key"]))
        if existing is None:
            existing = Alert(alert_key=str(alert["alert_key"]), created_at=now)
            db.add(existing)
            persisted[str(alert["alert_key"])] = existing
        existing.road_id = str(alert["road_id"])
        existing.severity = str(alert["severity"])
        existing.vc_ratio = float(alert["vc_ratio"])
        existing.message = str(alert["message"])
        if existing.status == "resolved":
            existing.status = "new"
        existing.updated_at = now
    for alert_key, existing in persisted.items():
        if alert_key not in current_keys and existing.status != "resolved":
            existing.status = "resolved"
            existing.updated_at = now
    db.commit()
    return [
        {
            "id": str(persisted.get(str(alert["alert_key"]), alert).id) if str(alert["alert_key"]) in persisted else str(alert["alert_key"]),
            "road_id": alert["road_id"],
            "severity": alert["severity"],
            "vc_ratio": alert["vc_ratio"],
            "message": alert["message"],
            "status": persisted[str(alert["alert_key"])].status if str(alert["alert_key"]) in persisted else "new",
        }
        for alert in alerts
    ]
