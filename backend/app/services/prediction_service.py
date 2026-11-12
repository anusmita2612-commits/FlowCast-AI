from __future__ import annotations

import pandas as pd

from app.core.config import settings


def _load_traffic_frame() -> pd.DataFrame:
    path = settings.RAW_DIR / "traffic_sensor_log.csv"
    frame = pd.read_csv(path)
    frame["timestamp"] = pd.to_datetime(frame["date"].astype(str) + " " + frame["time"], errors="coerce")
    return frame.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)


def build_prediction_payload(road_id: str, horizon_min: int, interpolated: bool = False) -> dict[str, object]:
    frame = _load_traffic_frame().dropna(subset=["traffic_volume", "avg_speed"]).copy()
    segment = frame[frame["road_id"] == road_id].sort_values("timestamp")
    if segment.empty:
        raise ValueError(f"No traffic records found for road_id={road_id!r}")

    recent = segment.tail(12)
    volume_baseline = float(recent["traffic_volume"].mean())
    speed_baseline = float(recent["avg_speed"].mean())

    horizon_scale = 1.0 + (max(horizon_min, 15) / 120.0) * 0.08
    forecast_volume = round(volume_baseline * horizon_scale, 2)
    forecast_speed = round(speed_baseline * max(0.74, 1.0 - (max(horizon_min, 15) / 180.0) * 0.12), 2)
    confidence = max(0.65, min(0.96, 0.88 - (recent["traffic_volume"].std(ddof=0) / 2000.0)))

    return {
        "road_id": road_id,
        "horizon_min": horizon_min,
        "interpolated": interpolated,
        "forecast": {"volume": forecast_volume, "speed": forecast_speed},
        "confidence": round(float(confidence), 3),
    }
