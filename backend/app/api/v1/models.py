from fastapi import APIRouter

router = APIRouter(prefix="/models", tags=["models"])


@router.get("/performance")
def performance() -> dict[str, str]:
    return {"status": "scaffolded", "note": "Model performance table will be generated after training."}
