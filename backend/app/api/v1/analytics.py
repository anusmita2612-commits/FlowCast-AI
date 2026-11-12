from fastapi import APIRouter

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/trends")
def trends() -> dict[str, list[float]]:
    return {"volume": [100, 110, 105], "speed": [55, 53, 57]}
