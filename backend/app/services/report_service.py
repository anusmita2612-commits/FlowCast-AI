from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache

import pandas as pd

from app.core.config import settings


@lru_cache(maxsize=1)
def _load_traffic_frame() -> pd.DataFrame:
    path = settings.RAW_DIR / "traffic_sensor_log.csv"
    frame = pd.read_csv(path)
    frame["timestamp"] = pd.to_datetime(frame["date"].astype(str) + " " + frame["time"], errors="coerce")
    return frame.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)


def _vc_ratio(volume: float, capacity: float) -> float:
    denom = max(float(capacity) / 2.0, 1.0)
    return float(volume) / denom


def build_summary_report() -> dict[str, object]:
    frame = _load_traffic_frame().dropna(subset=["traffic_volume", "avg_speed", "road_capacity"]).copy()
    if frame.empty:
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "roads": 0,
            "samples": 0,
            "average_volume": 0.0,
            "average_speed": 0.0,
            "latest_volume": 0.0,
            "dominant_congestion": "Free-flow",
            "alert_roads": 0,
            "corridor_risk": 0.0,
        }

    latest_by_road = frame.sort_values("timestamp").groupby("road_id", as_index=False).tail(1)
    latest_by_road["vc_ratio"] = latest_by_road.apply(lambda row: _vc_ratio(row["traffic_volume"], row["road_capacity"]), axis=1)
    latest_by_road["congestion_level"] = latest_by_road["vc_ratio"].apply(
        lambda ratio: "Severe" if ratio >= 1.0 else "Heavy" if ratio >= 0.8 else "Moderate" if ratio >= 0.5 else "Free-flow"
    )

    dominant = latest_by_road["congestion_level"].mode().iloc[0] if not latest_by_road.empty else "Free-flow"
    alert_roads = int((latest_by_road["vc_ratio"] > 0.85).sum())
    corridor_risk = float((latest_by_road["accident_count"].fillna(0) > 0).mean() * 100.0) if "accident_count" in latest_by_road.columns else 0.0

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "roads": int(frame["road_id"].nunique()),
        "samples": int(len(frame)),
        "average_volume": round(float(frame["traffic_volume"].mean()), 2),
        "average_speed": round(float(frame["avg_speed"].mean()), 2),
        "latest_volume": round(float(latest_by_road["traffic_volume"].mean()), 2),
        "dominant_congestion": dominant,
        "alert_roads": alert_roads,
        "corridor_risk": round(corridor_risk, 2),
    }
