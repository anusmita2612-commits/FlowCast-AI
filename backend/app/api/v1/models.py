from __future__ import annotations

from fastapi import APIRouter

from app.services.report_service import build_summary_report

router = APIRouter(prefix="/models", tags=["models"])


@router.get("/performance")
def performance() -> dict[str, object]:
    summary = build_summary_report()
    return {
        "status": "ready",
        "roads_monitored": summary["roads"],
        "latest_volume": summary["latest_volume"],
        "average_speed": summary["average_speed"],
        "dominant_congestion": summary["dominant_congestion"],
    }
