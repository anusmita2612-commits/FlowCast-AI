from fastapi import APIRouter

from app.services.prediction_service import build_prediction_payload
from app.services.report_service import _load_traffic_frame

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("")
def get_predictions() -> dict[str, object]:
    frame = _load_traffic_frame()
    road_id = frame["road_id"].dropna().iloc[0]
    return build_prediction_payload(road_id=road_id, horizon_min=15, interpolated=True)


@router.get("/{road_id}")
def get_prediction_for_road(road_id: str) -> dict[str, object]:
    return build_prediction_payload(road_id=road_id, horizon_min=15, interpolated=True)
