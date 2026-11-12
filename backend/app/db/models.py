from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text, UniqueConstraint

from app.core.db import Base


class Segment(Base):
    __tablename__ = "segments"

    id = Column(Integer, primary_key=True, index=True)
    road_id = Column(String, unique=True, index=True)
    road_name = Column(String, nullable=True)
    latitude = Column(Float)
    longitude = Column(Float)


class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (UniqueConstraint("road_id", "timestamp", name="uq_observation_road_timestamp"),)

    id = Column(Integer, primary_key=True, index=True)
    road_id = Column(String, index=True)
    timestamp = Column(DateTime)
    traffic_volume = Column(Float)
    avg_speed = Column(Float)
    occupancy = Column(Float)
    road_capacity = Column(Float)
    congestion_level = Column(String)
    accident_count = Column(Integer)
    weather_condition = Column(String)


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_key = Column(String, unique=True, index=True)
    road_id = Column(String, index=True)
    severity = Column(String)
    vc_ratio = Column(Float)
    message = Column(String)
    status = Column(String, default="new", index=True)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    recommendation_key = Column(String, unique=True, index=True)
    road_id = Column(String, index=True)
    horizon_min = Column(Integer)
    action = Column(String)
    reason = Column(String)
    expected_effect = Column(String)
    confidence = Column(Float)
    active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime)


class WeatherObservation(Base):
    __tablename__ = "weather_observations"
    __table_args__ = (UniqueConstraint("station_id", "timestamp", name="uq_weather_station_timestamp"),)

    id = Column(Integer, primary_key=True, index=True)
    station_id = Column(String, index=True)
    timestamp = Column(DateTime, index=True)
    weather_condition = Column(String)
    temperature = Column(Float)
    rainfall = Column(Float)
    visibility = Column(Float)


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, unique=True, index=True)
    public_holiday = Column(Boolean)
    holiday_name = Column(String)
    event_flag = Column(Boolean)
    event_name = Column(String)
    roadwork_flag = Column(Boolean)


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (UniqueConstraint("road_id", "target_timestamp", "model_version", "horizon_min", name="uq_prediction_lineage"),)

    id = Column(Integer, primary_key=True, index=True)
    road_id = Column(String, index=True)
    target_timestamp = Column(DateTime, index=True)
    model_version = Column(String, index=True)
    horizon_min = Column(Integer)
    interpolated = Column(Boolean, default=False)
    mean_volume = Column(Float)
    uncertainty_spread = Column(Float)


class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id = Column(Integer, primary_key=True, index=True)
    model_version = Column(String, unique=True, index=True)
    model_name = Column(String)
    training_window = Column(String)
    test_window = Column(String)
    metrics_json = Column(Text)
    artifact_path = Column(String)


class DataQualityLog(Base):
    __tablename__ = "data_quality_log"

    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String)
    checked_at = Column(DateTime, index=True)
    input_rows = Column(Integer)
    stored_rows = Column(Integer)
    duplicate_rows = Column(Integer)
    missing_key_rows = Column(Integer)
    invalid_timestamp_rows = Column(Integer)
