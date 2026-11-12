from __future__ import annotations

import numpy as np
import pandas as pd


def make_windows(df: pd.DataFrame, time_col: str = "timestamp", road_col: str = "road_id", window: int = 12, target_cols: list[str] | None = None) -> tuple[np.ndarray, np.ndarray]:
    target_cols = target_cols or ["traffic_volume", "avg_speed"]
    ordered = df.sort_values([road_col, time_col]).copy()
    road_ids = ordered[road_col].drop_duplicates().tolist()
    series = ordered.set_index([road_col, time_col]).sort_index()
    X_all: list[np.ndarray] = []
    y_all: list[np.ndarray] = []

    for road_id in road_ids:
        segment = series.loc[road_id].copy()
        for idx in range(window, len(segment)):
            x = segment.iloc[idx - window:idx][target_cols].to_numpy(dtype=float)
            y = segment.iloc[idx][target_cols].to_numpy(dtype=float)
            X_all.append(x)
            y_all.append(y)

    X = np.asarray(X_all, dtype=float)
    y = np.asarray(y_all, dtype=float)
    return X, y
