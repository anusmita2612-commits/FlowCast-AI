from fastapi import APIRouter

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
def list_alerts() -> list[dict[str, str]]:
    return [{"id": "A-001", "status": "new", "severity": "warning"}]
