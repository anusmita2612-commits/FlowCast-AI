from __future__ import annotations

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.db import Base
from app.db.models import Alert
from app.services import alert_engine


def test_alert_lifecycle_persists_until_breach_resolves(monkeypatch) -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    frame = pd.DataFrame([
        {
            "road_id": "NL-TEST",
            "timestamp": pd.Timestamp("2025-05-01 10:00:00"),
            "traffic_volume": 900.0,
            "avg_speed": 20.0,
            "road_capacity": 1000.0,
        }
    ])
    monkeypatch.setattr(alert_engine, "_load_traffic_frame", lambda: frame.copy())

    with Session(engine) as session:
        created = alert_engine.build_alerts(session)
        assert len(created) == 1
        assert created[0]["status"] == "new"
        alert = session.query(Alert).filter_by(road_id="NL-TEST").one()
        alert.status = "acknowledged"
        session.commit()

        active = alert_engine.build_alerts(session)
        assert active[0]["status"] == "acknowledged"

        frame.loc[0, "traffic_volume"] = 100.0
        monkeypatch.setattr(alert_engine, "_load_traffic_frame", lambda: frame.copy())
        assert alert_engine.build_alerts(session) == []
        session.refresh(alert)
        assert alert.status == "resolved"
