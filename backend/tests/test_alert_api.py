from __future__ import annotations

from collections.abc import Generator

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.db import Base, get_db
from app.db.models import Alert
from app.main import app
from app.services import alert_engine


def test_alert_acknowledge_and_resolve_api(monkeypatch) -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)

    def override_get_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    frame = pd.DataFrame([{
        "road_id": "NL-API",
        "timestamp": pd.Timestamp("2025-05-01 10:00:00"),
        "traffic_volume": 900.0,
        "avg_speed": 20.0,
        "road_capacity": 1000.0,
    }])
    monkeypatch.setattr(alert_engine, "_load_traffic_frame", lambda: frame.copy())
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            alerts = client.get("/api/v1/alerts").json()
            assert len(alerts) == 1
            alert_id = alerts[0]["id"]
            acknowledged = client.patch(f"/api/v1/alerts/{alert_id}", json={"status": "acknowledged"})
            assert acknowledged.status_code == 200
            assert acknowledged.json()["status"] == "acknowledged"
            assert client.get("/api/v1/alerts").json()[0]["status"] == "acknowledged"

            frame.loc[0, "traffic_volume"] = 100.0
            monkeypatch.setattr(alert_engine, "_load_traffic_frame", lambda: frame.copy())
            assert client.get("/api/v1/alerts").json() == []
            with Session(engine) as session:
                stored = session.query(Alert).one()
                assert stored.status == "resolved"
    finally:
        app.dependency_overrides.pop(get_db, None)
