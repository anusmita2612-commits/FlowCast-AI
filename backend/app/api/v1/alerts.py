from fastapi import APIRouter

from app.services.alert_engine import build_alerts

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
def list_alerts() -> list[dict[str, object]]:
    return build_alerts()
