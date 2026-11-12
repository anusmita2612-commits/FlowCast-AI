from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from fastapi import APIRouter
from fastapi import HTTPException, Query

from app.services.report_service import _load_traffic_frame, build_summary_report
from app.core.config import settings

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
def summary() -> dict[str, object]:
    return build_summary_report()


@router.get("/trends")
def trends() -> dict[str, list[float] | list[str]]:
    frame = _load_traffic_frame().dropna(subset=["traffic_volume", "avg_speed"]).copy()
    daily = (
        frame.assign(day=frame["timestamp"].dt.floor("D"))
        .groupby("day", as_index=False)
        .agg(volume=("traffic_volume", "mean"), speed=("avg_speed", "mean"))
        .sort_values("day")
    )
    return {
        "labels": [ts.strftime("%Y-%m-%d") for ts in pd.to_datetime(daily["day"])],
        "volume": [float(value) for value in daily["volume"]],
        "speed": [float(value) for value in daily["speed"]],
    }


@router.get("/heatmap")
def heatmap() -> dict[str, object]:
    frame = _load_traffic_frame().dropna(subset=["traffic_volume", "road_capacity"]).copy()
    frame["timestamp"] = pd.to_datetime(frame["timestamp"])
    frame["vc_ratio"] = frame["traffic_volume"] / (frame["road_capacity"] / 2.0).clip(lower=1.0)
    frame["time_bucket"] = frame["timestamp"].dt.floor("6h").dt.strftime("%Y-%m-%d %H:%M")
    grouped = frame.groupby(["road_id", "time_bucket"], as_index=False).agg(vc_ratio=("vc_ratio", "mean"), volume=("traffic_volume", "mean"))
    return {"cells": grouped.to_dict(orient="records")}


@router.get("/compare")
def compare(road_ids: str = Query(..., description="Comma-separated road IDs")) -> dict[str, object]:
    selected = [road_id.strip() for road_id in road_ids.split(",") if road_id.strip()][:10]
    frame = _load_traffic_frame()
    frame = frame[frame["road_id"].isin(selected)]
    if frame.empty:
        return {"roads": [], "labels": [], "series": []}
    frame["timestamp"] = pd.to_datetime(frame["timestamp"])
    grouped = frame.groupby([frame["timestamp"].dt.floor("D"), "road_id"], as_index=False).agg(volume=("traffic_volume", "mean"), speed=("avg_speed", "mean"))
    grouped = grouped.rename(columns={"timestamp": "day"})
    return {"roads": selected, "series": grouped.to_dict(orient="records")}


@router.get("/weather-impact")
def weather_impact() -> dict[str, object]:
    traffic_path = settings.RAW_DIR / "traffic_sensor_log.csv"
    weather_path = settings.RAW_DIR / "weather_observations.csv"
    traffic = pd.read_csv(traffic_path)
    weather = pd.read_csv(weather_path)
    traffic["timestamp"] = pd.to_datetime(traffic["date"].astype(str) + " " + traffic["time"].astype(str), errors="coerce").dt.floor("h")
    weather["timestamp"] = pd.to_datetime(weather["date"].astype(str) + " " + weather["time"].astype(str), dayfirst=True, errors="coerce")
    merged = traffic.merge(weather, left_on=["weather_station_id", "timestamp"], right_on=["station_id", "timestamp"], how="inner")
    grouped = merged.groupby("weather_condition", dropna=False).agg(samples=("traffic_volume", "count"), mean_volume=("traffic_volume", "mean"), mean_speed=("avg_speed", "mean"), mean_visibility=("visibility", "mean"), mean_rainfall=("rainfall", "mean")).reset_index()
    return {"conditions": grouped.fillna(0).to_dict(orient="records")}


@router.get("/forecasts")
def forecasts(road_id: str | None = None, limit: int = Query(default=500, ge=1, le=5000)) -> dict[str, object]:
    path = settings.PROJECT_ROOT / "models" / "test_forecasts.csv"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Held-out forecasts are not available; run the model benchmark first.")
    frame = pd.read_csv(path)
    if road_id:
        frame = frame[frame["road_id"] == road_id]
    return {"rows": frame.tail(limit).to_dict(orient="records")}


@router.get("/feature-importance")
def feature_importance() -> dict[str, float]:
    path = settings.PROJECT_ROOT / "models" / "feature_importance.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Feature importance is unavailable; run the model benchmark first.")
    return json.loads(path.read_text(encoding="utf-8"))
