from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.config import settings
from pipeline.clean import clean_sensor_data
from pipeline.dataset import make_windows
from pipeline.features import add_lag_and_rolling_features, add_time_features
from pipeline.graph import build_adjacency_matrix
from pipeline.ml_baselines import linear_regression_numpy_gradient_descent
from pipeline.stgnn import diffusion_conv


def _demo_sensor_frame() -> pd.DataFrame:
    rows = []
    for road_id in ["NL-001", "NL-002"]:
        for idx in range(6):
            ts = pd.Timestamp("2025-01-01 00:00:00") + pd.Timedelta(minutes=30 * idx)
            rows.append(
                {
                    "road_id": road_id,
                    "road_name": f"{road_id}-Road",
                    "date": ts.date(),
                    "time": ts.strftime("%H:%M"),
                    "timestamp": ts,
                    "traffic_volume": 200 + idx * 20,
                    "avg_speed": 60.0,
                    "occupancy": 40.0,
                    "traffic_volume": 200 + idx * 20,
                    "road_capacity": 400,
                    "weather_condition": "Clear",
                    "latitude": 12.0 + (0 if road_id == "NL-001" else 0.01),
                    "longitude": 77.0 + (0 if road_id == "NL-001" else 0.01),
                    "congestion_level": "Moderate",
                    "vehicle_type_dist": '{"car": 0.7, "2w": 0.1, "lcv": 0.1, "hcv": 0.1}',
                }
            )
    rows[0]["traffic_volume"] = -10
    rows[0]["avg_speed"] = 250
    rows[3]["traffic_volume"] = np.nan
    rows[3]["timestamp"] = pd.Timestamp("2025-01-01 00:00:00") + pd.Timedelta(minutes=30 * 3)
    return pd.DataFrame(rows)


def test_clean_sensor_data_reindexes_and_removes_outliers() -> None:
    frame = _demo_sensor_frame()
    cleaned = clean_sensor_data(frame, expected_segments=2)
    assert "timestamp" in cleaned.columns
    assert cleaned["traffic_volume"].notna().all()
    assert (cleaned["traffic_volume"] >= 0).all()
    assert (cleaned["avg_speed"] <= 200).all()


def test_feature_lags_are_shifted() -> None:
    df = _demo_sensor_frame().head(6)
    features = add_time_features(add_lag_and_rolling_features(df))
    assert "traffic_volume_lag_1" in features.columns
    assert features["traffic_volume_lag_1"].isna().sum() >= 1
    assert features["hour_sin"].notna().all()


def test_graph_has_nonzero_adjacency() -> None:
    segs = pd.DataFrame(
        [
            {"road_id": "NL-001", "latitude": 12.0, "longitude": 77.0},
            {"road_id": "NL-002", "latitude": 12.01, "longitude": 77.01},
            {"road_id": "NL-003", "latitude": 12.02, "longitude": 77.02},
        ]
    )
    adj, edges = build_adjacency_matrix(segs, k=2, radius_km=10, sigma=1200.0)
    assert adj.shape == (3, 3)
    assert adj.sum() > 0
    assert len(edges) > 0


def test_make_windows_produces_tensor_shape() -> None:
    df = _demo_sensor_frame()
    feature_df = add_lag_and_rolling_features(df)
    X, y = make_windows(feature_df, window=3, target_cols=["traffic_volume", "avg_speed"])
    assert X.ndim == 3
    assert y.ndim == 2
    assert X.shape[1] == 3


def test_linear_regression_numpy_gradient_descent_reduces_loss() -> None:
    rng = np.random.default_rng(7)
    X = np.linspace(0.0, 10.0, 200, dtype=float).reshape(-1, 1)
    y = 3.0 * X[:, 0] + 5.0 + rng.normal(0.0, 0.5, size=X.shape[0])
    model = linear_regression_numpy_gradient_descent(X, y, learning_rate=0.05, epochs=300)
    assert model["loss"] < 4.0
    assert np.isfinite(model["bias"])
    assert model["weights"].shape == (1,)


def test_diffusion_conv_normalizes_neighbor_messages() -> None:
    A = np.array([[0.0, 1.0, 1.0], [1.0, 0.0, 0.0], [1.0, 0.0, 0.0]], dtype=float)
    X = np.array([[1.0], [2.0], [3.0]], dtype=float)
    Y = diffusion_conv(A, X)
    assert Y.shape == (3, 1)
    assert np.allclose(Y[0], np.array([2.5]), atol=1e-6)
    assert np.allclose(Y[1], np.array([1.0]), atol=1e-6)
    assert np.allclose(Y[2], np.array([1.0]), atol=1e-6)


def test_data_paths_resolve_to_project_root() -> None:
    assert settings.RAW_DIR.exists()
    assert (settings.RAW_DIR / "traffic_sensor_log.csv").exists()
