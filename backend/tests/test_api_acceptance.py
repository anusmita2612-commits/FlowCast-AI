from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def test_data_backed_analytics_routes() -> None:
    with TestClient(app) as client:
        routes = [
            "/api/v1/analytics/summary",
            "/api/v1/analytics/trends",
            "/api/v1/analytics/heatmap",
            "/api/v1/analytics/compare?road_ids=NL-001,NL-002",
            "/api/v1/analytics/weather-impact",
            "/api/v1/segments",
            "/api/v1/alerts",
            "/api/v1/recommendations?horizon=30",
            "/api/v1/models/performance",
            "/api/v1/models/cards",
            "/api/v1/reports/summary",
            "/api/v1/reports/summary?format=csv",
            "/api/v1/reports/summary?format=md&from=2025-05-01&to=2025-05-31",
            "/api/v1/reports/data-quality",
        ]
        responses = {path: client.get(path) for path in routes}
        assert all(response.status_code == 200 for response in responses.values())
        assert responses["/api/v1/analytics/summary"].json()["roads"] == 25
        assert len(responses["/api/v1/segments"].json()["segments"]) == 25
        assert len(responses["/api/v1/recommendations?horizon=30"].json()) == 25
        assert responses["/api/v1/reports/summary?format=csv"].headers["content-type"].startswith("text/csv")
        assert responses["/api/v1/reports/summary?format=md&from=2025-05-01&to=2025-05-31"].text.startswith("# FlowCast summary")
        assert "traffic_sensor_log.csv" in responses["/api/v1/reports/data-quality"].json()["report"]


def test_trained_prediction_lineage_when_artifacts_exist() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/predictions?road_id=NL-001&horizon_min=30")
        if (settings.PROJECT_ROOT / "models" / "live_predictions.json").exists():
            assert response.status_code == 200
            payload = response.json()
            assert payload["model_version"]
            assert payload["input_window"]["start"] < payload["input_window"]["end"]
            assert payload["forecast"]["volume"] > 0
        else:
            assert response.status_code == 503
        assert client.get("/api/v1/predictions?road_id=NL-001&horizon_min=60").status_code == 503
