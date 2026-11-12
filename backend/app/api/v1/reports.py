from fastapi import APIRouter

from app.services.report_service import build_summary_report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary")
def summary() -> dict[str, object]:
    return build_summary_report()
