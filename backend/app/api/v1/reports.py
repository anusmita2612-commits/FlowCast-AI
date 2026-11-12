from fastapi import APIRouter

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary")
def summary() -> dict[str, str]:
    return {"report": "data-quality", "status": "scaffolded"}
