from __future__ import annotations

import pandas as pd
from fastapi import APIRouter

from app.services.report_service import _load_traffic_frame, build_summary_report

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
