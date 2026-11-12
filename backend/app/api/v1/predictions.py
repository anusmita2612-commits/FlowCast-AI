from fastapi import APIRouter

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("")
def get_predictions() -> dict[str, str | bool]:
    return {"model_version": "baseline-v0", "interpolated": True, "status": "ready"}
