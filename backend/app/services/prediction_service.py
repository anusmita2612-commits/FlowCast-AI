from __future__ import annotations


def build_prediction_payload(road_id: str, horizon_min: int, interpolated: bool = False) -> dict[str, object]:
    return {
        "road_id": road_id,
        "horizon_min": horizon_min,
        "interpolated": interpolated,
        "forecast": {"volume": 0.0, "speed": 0.0},
        "confidence": 0.0,
    }
