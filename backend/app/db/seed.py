from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import delete, insert
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.db import ensure_schema, engine as app_engine
from app.db.models import CalendarEvent, DataQualityLog, ModelRegistry, Observation, Prediction, Segment, WeatherObservation


def _records(frame: pd.DataFrame, fields: dict[str, str]) -> list[dict[str, object]]:
    selected = frame[list(fields)].rename(columns=fields).replace({pd.NA: None, float("nan"): None})
    return selected.to_dict(orient="records")


def _insert_chunks(session, model, records: list[dict[str, object]], batch_size: int = 5000) -> int:
    for offset in range(0, len(records), batch_size):
        session.execute(insert(model), records[offset : offset + batch_size])
    return len(records)


def seed_database(database_engine: Engine | None = None) -> dict[str, object]:
    target_engine = database_engine or app_engine
    ensure_schema(target_engine)
    traffic_path = settings.RAW_DIR / "traffic_sensor_log.csv"
    weather_path = settings.RAW_DIR / "weather_observations.csv"
    calendar_path = settings.RAW_DIR / "calendar_events.csv"
    forecast_path = settings.PROJECT_ROOT / "models" / "test_forecasts.csv"
    benchmark_path = settings.PROJECT_ROOT / "models" / "benchmark_results.json"
    traffic = pd.read_csv(traffic_path)
    traffic_input_rows = len(traffic)
    missing_key_mask = traffic[["road_id", "date", "time"]].isna().any(axis=1)
    traffic_missing_keys = int(missing_key_mask.sum())
    traffic["timestamp"] = pd.to_datetime(traffic["date"].astype(str) + " " + traffic["time"].astype(str), errors="coerce")
    invalid_timestamp_mask = traffic["timestamp"].isna() & ~missing_key_mask
    traffic_invalid_timestamps = int(invalid_timestamp_mask.sum())
    valid_traffic = traffic.dropna(subset=["road_id", "timestamp"])
    traffic_duplicate_rows = int(valid_traffic.duplicated(["road_id", "timestamp"]).sum())
    traffic = valid_traffic.drop_duplicates(["road_id", "timestamp"], keep="last")
    weather = pd.read_csv(weather_path)
    weather["timestamp"] = pd.to_datetime(weather["date"].astype(str) + " " + weather["time"].astype(str), dayfirst=True, errors="coerce")
    weather = weather.dropna(subset=["station_id", "timestamp"]).drop_duplicates(["station_id", "timestamp"], keep="last")
    calendar = pd.read_csv(calendar_path)
    calendar["date"] = pd.to_datetime(calendar["date"], errors="coerce")
    calendar = calendar.dropna(subset=["date"]).drop_duplicates(["date"], keep="last")

    segment_columns = ["road_id", "road_name", "latitude", "longitude"]
    segments = traffic[segment_columns].drop_duplicates("road_id").to_dict(orient="records")
    observations = _records(traffic, {
        "road_id": "road_id", "timestamp": "timestamp", "traffic_volume": "traffic_volume",
        "avg_speed": "avg_speed", "occupancy": "occupancy", "road_capacity": "road_capacity",
        "congestion_level": "congestion_level", "accident_count": "accident_count",
    })
    weather_records = _records(weather, {
        "station_id": "station_id", "timestamp": "timestamp", "weather_condition": "weather_condition",
        "temperature": "temperature", "rainfall": "rainfall", "visibility": "visibility",
    })
    calendar_records = _records(calendar, {
        "date": "date", "public_holiday": "public_holiday", "holiday_name": "holiday_name",
        "event_flag": "event_flag", "event_name": "event_name", "roadwork_flag": "roadwork_flag",
    })
    forecast_records: list[dict[str, object]] = []
    model_records: list[dict[str, object]] = []
    if forecast_path.exists():
        forecasts = pd.read_csv(forecast_path)
        forecasts["target_timestamp"] = pd.to_datetime(forecasts["timestamp"], errors="coerce")
        forecasts["model_version"] = "benchmark-seed17-v1"
        forecasts["horizon_min"] = 30
        forecasts["interpolated"] = False
        forecasts = forecasts.dropna(subset=["road_id", "target_timestamp"])
        forecast_records = _records(forecasts, {
            "road_id": "road_id", "target_timestamp": "target_timestamp", "model_version": "model_version",
            "horizon_min": "horizon_min", "interpolated": "interpolated",
            "ensemble_mean": "mean_volume", "ensemble_spread": "uncertainty_spread",
        })
    if benchmark_path.exists():
        benchmark = json.loads(benchmark_path.read_text(encoding="utf-8"))
        for model_name, metrics in benchmark.get("metrics", {}).items():
            model_records.append({
                "model_version": f"{model_name}-seed{benchmark['seed']}-v1",
                "model_name": model_name,
                "training_window": benchmark["training_window"],
                "test_window": benchmark["test_window"],
                "metrics_json": json.dumps(metrics, sort_keys=True),
                "artifact_path": f"models/{model_name}.pt" if model_name in {"gru", "diffusion_gru"} else "models/classical_models.joblib",
            })

    factory = sessionmaker(bind=target_engine, autoflush=False, expire_on_commit=False)
    with factory.begin() as session:
        for model in (Prediction, ModelRegistry, Observation, WeatherObservation, CalendarEvent, Segment):
            session.execute(delete(model))
        _insert_chunks(session, Segment, segments)
        observation_count = _insert_chunks(session, Observation, observations)
        weather_count = _insert_chunks(session, WeatherObservation, weather_records)
        calendar_count = _insert_chunks(session, CalendarEvent, calendar_records)
        prediction_count = _insert_chunks(session, Prediction, forecast_records)
        model_count = _insert_chunks(session, ModelRegistry, model_records)
        session.add(DataQualityLog(
            source_name=traffic_path.name,
            checked_at=datetime.now(timezone.utc),
            input_rows=traffic_input_rows,
            stored_rows=len(traffic),
            duplicate_rows=max(traffic_duplicate_rows, 0),
            missing_key_rows=traffic_missing_keys,
            invalid_timestamp_rows=traffic_invalid_timestamps,
        ))

    return {
        "status": "seeded",
        "message": "Traffic, weather, and calendar records were loaded into the configured database.",
        "road_count": len(segments),
        "observations": observation_count,
        "weather_observations": weather_count,
        "calendar_events": calendar_count,
        "predictions": prediction_count,
        "models_registered": model_count,
        "traffic_input_rows": traffic_input_rows,
        "traffic_stored_rows": len(traffic),
        "traffic_duplicate_rows": max(traffic_duplicate_rows, 0),
        "traffic_missing_key_rows": traffic_missing_keys,
        "traffic_invalid_timestamp_rows": traffic_invalid_timestamps,
    }


if __name__ == "__main__":
    print(json.dumps(seed_database(), indent=2))
