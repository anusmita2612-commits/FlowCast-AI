from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def load_raw_frames(raw_dir: str | Path | None = None) -> dict[str, pd.DataFrame]:
    """Load traffic, weather and calendar inputs if they already exist.

    If the data is not present, return an empty dictionary so the project can still
    be scaffolded and unit-tested with synthetic data.
    """
    base_dir = Path(raw_dir) if raw_dir is not None else Path(__file__).resolve().parents[2] / "data" / "raw"
    frames: dict[str, pd.DataFrame] = {}
    for name in ["traffic_sensor_log.csv", "weather_observations.csv", "calendar_events.csv"]:
        file_path = base_dir / name
        if file_path.exists():
            df = pd.read_csv(file_path)
            frames[name] = df
    return frames


def parse_weather_dates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], dayfirst=True, errors="coerce")
    return out


def parse_traffic_dates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in ["date", "time"]:
        if col in out.columns and out[col].notna().any():
            pass
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce")
    if "time" in out.columns:
        out["timestamp"] = pd.to_datetime(out["date"].astype(str) + " " + out["time"].astype(str), errors="coerce")
    return out
