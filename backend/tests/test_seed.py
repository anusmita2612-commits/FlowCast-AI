from __future__ import annotations

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db.models import CalendarEvent, DataQualityLog, ModelRegistry, Observation, Prediction, Segment, WeatherObservation
from app.db.seed import seed_database


def test_seed_is_idempotent_and_loads_lineage() -> None:
    engine = create_engine("sqlite:///:memory:")
    first = seed_database(engine)
    second = seed_database(engine)

    assert first["road_count"] == second["road_count"] == 25
    assert first["observations"] == second["observations"]
    assert first["weather_observations"] == second["weather_observations"]
    assert first["calendar_events"] == second["calendar_events"]
    assert first["predictions"] == second["predictions"]
    for seed_result in (first, second):
        accounted_rows = (
            seed_result["traffic_stored_rows"]
            + seed_result["traffic_duplicate_rows"]
            + seed_result["traffic_missing_key_rows"]
            + seed_result["traffic_invalid_timestamp_rows"]
        )
        assert accounted_rows == seed_result["traffic_input_rows"]

    with Session(engine) as session:
        counts = {
            model.__name__: session.scalar(select(func.count()).select_from(model))
            for model in (Segment, Observation, WeatherObservation, CalendarEvent, Prediction, ModelRegistry, DataQualityLog)
        }
    assert counts["Segment"] == 25
    assert counts["Observation"] == first["observations"]
    assert counts["WeatherObservation"] == first["weather_observations"]
    assert counts["CalendarEvent"] == first["calendar_events"]
    assert counts["Prediction"] == first["predictions"]
    assert counts["ModelRegistry"] == first["models_registered"]
    assert counts["DataQualityLog"] == 2
