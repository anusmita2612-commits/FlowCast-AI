from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.services.recommendation_engine import build_recommendations

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("")
def list_recommendations(
    horizon: int = Query(default=30, ge=15, le=60),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    return build_recommendations(db, horizon_min=horizon)