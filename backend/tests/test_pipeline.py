from __future__ import annotations

import numpy as np
import pandas as pd

from pipeline.clean import clean_sensor_data
from pipeline.dataset import make_windows
from pipeline.features import add_lag_and_rolling_features, add_time_features
from pipeline.graph import build_adjacency_matrix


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
