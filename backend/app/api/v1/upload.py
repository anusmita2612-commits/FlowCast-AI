from fastapi import APIRouter

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("")
def upload_csv() -> dict[str, str]:
    return {"status": "accepted", "message": "Upload path is implemented as a scaffold."}
