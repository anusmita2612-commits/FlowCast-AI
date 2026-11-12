from __future__ import annotations

import json

import pandas as pd

from app.core.config import settings


def _load_traffic_frame() -> pd.DataFrame:
    path = settings.RAW_DIR / "traffic_sensor_log.csv"
    frame = pd.read_csv(path)
    frame["timestamp"] = pd.to_datetime(frame["date"].astype(str) + " " + frame["time"], errors="coerce")
    return frame.dropna(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)


def build_prediction_payload(road_id: str, horizon_min: int, interpolated: bool | None = None) -> dict[str, object]:
    if horizon_min not in {15, 30}:
        raise ValueError("Only 15-minute interpolated and 30-minute model forecasts are available.")
    model_path = settings.PROJECT_ROOT / "models" / "live_predictions.json"
    if not model_path.exists():
        raise FileNotFoundError("Trained inference output is missing; run the model benchmark first.")
    model_output = json.loads(model_path.read_text(encoding="utf-8"))
    road_forecast = model_output.get("roads", {}).get(road_id)
    if road_forecast is None:
        raise ValueError(f"No trained forecast found for road_id={road_id!r}")

    direct_volume = float(road_forecast["forecast_volume"])
    observed_volume = float(road_forecast["observed_volume"])
    forecast_volume = observed_volume + 0.5 * (direct_volume - observed_volume) if horizon_min == 15 else direct_volume
    output_interpolated = horizon_min == 15 if interpolated is None else interpolated
    origin = pd.Timestamp(model_output["origin_timestamp"])
    frame = _load_traffic_frame().dropna(subset=["traffic_volume", "avg_speed"]).copy()
    segment = frame[frame["road_id"] == road_id].sort_values("timestamp")
    if segment.empty:
        raise ValueError(f"No traffic records found for road_id={road_id!r}")
    observed_speed = float(segment.tail(1)["avg_speed"].iloc[0])

    return {
        "road_id": road_id,
        "horizon_min": horizon_min,
        "interpolated": output_interpolated,
        "forecast": {"volume": round(forecast_volume, 2)},
        "observed": {"volume": round(observed_volume, 2), "speed": round(observed_speed, 2)},
        "confidence": round(float(road_forecast["confidence"]), 3),
        "uncertainty_spread": round(float(road_forecast["ensemble_spread"]), 3),
        "accident_score": round(float(road_forecast["accident_score"]), 4),
        "model_version": model_output["model_version"],
        "input_window": {"start": model_output["input_window_start"], "end": origin.isoformat()},
        "forecast_timestamp": (origin + pd.Timedelta(minutes=horizon_min)).isoformat(),
    }
