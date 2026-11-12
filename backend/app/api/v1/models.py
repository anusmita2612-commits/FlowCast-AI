from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter
from fastapi import HTTPException

from app.core.config import settings
from app.services.report_service import build_summary_report

router = APIRouter(prefix="/models", tags=["models"])


@router.get("/performance")
def performance() -> dict[str, object]:
    benchmark_path = settings.PROJECT_ROOT / "models" / "benchmark_results.json"
    if benchmark_path.exists():
        benchmark = json.loads(benchmark_path.read_text(encoding="utf-8"))
        return {key: benchmark[key] for key in ("seed", "training_window", "test_window", "forecast_horizon_minutes", "roads", "metrics")} | {"status": "trained"}
    summary = build_summary_report()
    return {
        "status": "ready",
        "roads_monitored": summary["roads"],
        "latest_volume": summary["latest_volume"],
        "average_speed": summary["average_speed"],
        "dominant_congestion": summary["dominant_congestion"],
    }


@router.get("/feature-importance")
def feature_importance() -> dict[str, float]:
    path = settings.PROJECT_ROOT / "models" / "feature_importance.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Feature importance is unavailable; run model training first.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/cards")
def model_cards() -> dict[str, str]:
    folder = settings.PROJECT_ROOT / "models"
    cards = {path.stem.removesuffix("_card"): path.read_text(encoding="utf-8") for path in folder.glob("*_card.md")}
    return cards


@router.get("/evaluation-details")
def evaluation_details() -> dict[str, object]:
    path = settings.PROJECT_ROOT / "models" / "benchmark_results.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Evaluation curves are unavailable; run model training first.")
    result = json.loads(path.read_text(encoding="utf-8"))
    return result.get("evaluation_details", {})
