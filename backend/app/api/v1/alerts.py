from typing import Literal
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.db.models import Alert
from app.services.alert_engine import build_alerts

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
def list_alerts(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    return build_alerts(db)


class AlertStatusUpdate(BaseModel):
    status: Literal["acknowledged", "resolved"]


@router.patch("/{alert_id}")
def update_alert(alert_id: int, payload: AlertStatusUpdate, db: Session = Depends(get_db)) -> dict[str, object]:
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = payload.status
    alert.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return {"id": str(alert.id), "status": alert.status}
