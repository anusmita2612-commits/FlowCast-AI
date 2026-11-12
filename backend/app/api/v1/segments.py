from __future__ import annotations

from fastapi import APIRouter

from app.services.report_service import _load_traffic_frame

router = APIRouter(prefix="/segments", tags=["segments"])


@router.get("")
def list_segments() -> dict[str, list[dict[str, object]]]:
    frame = _load_traffic_frame().dropna(subset=["traffic_volume", "avg_speed", "road_capacity"]).copy()
    latest = frame.sort_values("timestamp").groupby("road_id", as_index=False).tail(1)
    latest["vc_ratio"] = latest.apply(lambda row: row["traffic_volume"] / max((row["road_capacity"] / 2.0), 1.0), axis=1)
    latest["status"] = latest["vc_ratio"].apply(
        lambda ratio: "Severe" if ratio >= 1.0 else "Heavy" if ratio >= 0.8 else "Moderate" if ratio >= 0.5 else "Free-flow"
    )

    segments = [
        {
            "road_id": row["road_id"],
            "road_name": row["road_name"],
            "status": row["status"],
            "vc_ratio": round(float(row["vc_ratio"]), 3),
            "volume": round(float(row["traffic_volume"]), 2),
            "speed": round(float(row["avg_speed"]), 2),
        }
        for row in latest.to_dict(orient="records")
    ]
    return {"segments": segments}
