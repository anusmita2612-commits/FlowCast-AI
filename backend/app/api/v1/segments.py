from fastapi import APIRouter

router = APIRouter(prefix="/segments", tags=["segments"])


@router.get("")
def list_segments() -> dict[str, list[str]]:
    return {"segments": ["NL-001", "NL-002", "NL-003"]}
