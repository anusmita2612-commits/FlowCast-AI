from fastapi import APIRouter, HTTPException, Query

from app.services.prediction_service import build_prediction_payload
from app.services.report_service import _load_traffic_frame

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("")
def get_predictions(road_id: str | None = None, horizon_min: int = Query(default=15)) -> dict[str, object]:
    frame = _load_traffic_frame()
    selected_road = road_id or str(frame["road_id"].dropna().iloc[0])
    try:
        return build_prediction_payload(road_id=selected_road, horizon_min=horizon_min)
    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.get("/{road_id}")
def get_prediction_for_road(road_id: str, horizon_min: int = Query(default=15)) -> dict[str, object]:
    try:
        return build_prediction_payload(road_id=road_id, horizon_min=horizon_min)
    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
