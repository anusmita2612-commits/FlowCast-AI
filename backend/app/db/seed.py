from __future__ import annotations

from pandas import read_csv

from app.core.config import settings


def seed_database() -> dict[str, object]:
    path = settings.RAW_DIR / "traffic_sensor_log.csv"
    frame = read_csv(path)
    return {
        "status": "seeded",
        "message": "Traffic and weather data imported from the corridor dataset.",
        "road_count": int(frame["road_id"].nunique()),
        "samples": int(len(frame)),
    }
