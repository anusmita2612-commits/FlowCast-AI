from __future__ import annotations

import pandas as pd

from app.core.config import settings


def _load_traffic_frame() -> pd.DataFrame:
    path = settings.RAW_DIR / "traffic_sensor_log.csv"
    frame = pd.read_csv(path)
    frame["timestamp"] = pd.to_datetime(frame["date"].astype(str) + " " + frame["time"], errors="coerce")
    return frame.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)


def evaluate_bottleneck_rule(volume: float, capacity: float) -> bool:
    vc_ratio = volume / max((capacity / 2.0), 1.0)
    return vc_ratio > 0.85


def build_alerts() -> list[dict[str, object]]:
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
                "id": f"A-{row.road_id}",
                "road_id": row.road_id,
                "severity": severity,
                "vc_ratio": round(float(vc_ratio), 3),
                "message": f"{row.road_id} is operating above the recommended corridor threshold.",
            }
        )

    return alerts[:10]
