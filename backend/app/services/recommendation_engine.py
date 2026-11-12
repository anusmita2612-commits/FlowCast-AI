from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Recommendation


def recommend_action(condition: str, vc_ratio: float = 0.0, speed_delta: float = 0.0, signal_timing: float = 0.0) -> dict[str, str | float]:
    normalized = condition.strip().lower()

    if vc_ratio > 0.85 and speed_delta < 0:
        extension = min(15.0, max(5.0, signal_timing * 0.1))
        return {
            "action": f"Consider extending the green phase by {extension:.0f} seconds.",
            "reason": "Volume-to-capacity pressure is high and observed speed is falling.",
            "expected_effect": "May improve discharge through the segment; verify against queue observations.",
            "confidence": 0.75,
        }
    if normalized in {"severe", "heavy"} or vc_ratio >= 1.0:
        return {
            "action": "Dispatch operations support and review an alternate route.",
            "reason": "Observed congestion is severe or demand exceeds estimated segment capacity.",
            "expected_effect": "Supports incident response; no automatic traffic control is performed.",
            "confidence": 0.7,
        }
    if normalized == "moderate" or vc_ratio > 0.65:
        return {
            "action": "Review signal timing and monitor queue growth.",
            "reason": "Current demand is approaching the corridor bottleneck threshold.",
            "expected_effect": "Earlier operator review may reduce the chance of queue spillback.",
            "confidence": 0.65,
        }
    return {
        "action": "Continue standard monitoring.",
        "reason": "Current demand remains below the corridor operating threshold.",
        "expected_effect": "No operational intervention is recommended from the available observations.",
        "confidence": 0.6,
    }


def build_recommendations(db: Session | None = None, horizon_min: int = 30) -> list[dict[str, object]]:
    path = settings.RAW_DIR / "traffic_sensor_log.csv"
    frame = pd.read_csv(path)
    frame["timestamp"] = pd.to_datetime(frame["date"].astype(str) + " " + frame["time"].astype(str), errors="coerce")
    frame = frame.dropna(subset=["timestamp", "traffic_volume", "road_capacity", "avg_speed"])
    frame = frame.sort_values(["road_id", "timestamp"])
    latest = frame.groupby("road_id", as_index=False).tail(1)
    speed_delta = frame.groupby("road_id")["avg_speed"].transform(lambda values: values.diff().rolling(4, min_periods=1).mean())
    frame = frame.assign(speed_delta=speed_delta)
    latest_deltas = frame.groupby("road_id", as_index=False).tail(1).set_index("road_id")["speed_delta"]
    now = datetime.now(timezone.utc)
    recommendations: list[dict[str, object]] = []

    for row in latest.itertuples(index=False):
        ratio = float(row.traffic_volume) / max(float(row.road_capacity) / 2.0, 1.0)
        severity = "Severe" if ratio >= 1.0 else "Heavy" if ratio >= 0.8 else "Moderate" if ratio >= 0.5 else "Free-flow"
        action = recommend_action(severity, ratio, float(latest_deltas.get(row.road_id, 0.0)), float(getattr(row, "signal_timing", 0.0) or 0.0))
        recommendations.append({
            "recommendation_key": f"{row.road_id}:{row.timestamp.isoformat()}:{horizon_min}",
            "road_id": row.road_id,
            "horizon_min": horizon_min,
            "vc_ratio": round(ratio, 3),
            **action,
        })

    if db is None:
        return recommendations

    existing = {item.recommendation_key: item for item in db.query(Recommendation).filter(Recommendation.active.is_(True)).all()}
    active_keys = {str(item["recommendation_key"]) for item in recommendations}
    for payload in recommendations:
        key = str(payload["recommendation_key"])
        item = existing.get(key)
        if item is None:
            item = Recommendation(recommendation_key=key, created_at=now)
            db.add(item)
            existing[key] = item
        item.road_id = str(payload["road_id"])
        item.horizon_min = int(payload["horizon_min"])
        item.action = str(payload["action"])
        item.reason = str(payload["reason"])
        item.expected_effect = str(payload["expected_effect"])
        item.confidence = float(payload["confidence"])
        item.active = True
    for key, item in existing.items():
        if key not in active_keys:
            item.active = False
    db.commit()
    return [{**payload, "id": str(existing[payload["recommendation_key"]].id) if payload["recommendation_key"] in existing else None} for payload in recommendations]
