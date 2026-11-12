from __future__ import annotations

import numpy as np
import pandas as pd


def make_windows(
    df: pd.DataFrame,
    time_col: str = "timestamp",
    road_col: str = "road_id",
    window: int = 12,
    target_cols: list[str] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    target_cols = target_cols or ["traffic_volume", "avg_speed"]
    ordered = df.sort_values([road_col, time_col]).copy()
    road_ids = ordered[road_col].drop_duplicates().tolist()
    series = ordered.set_index([road_col, time_col]).sort_index()
    X_all: list[np.ndarray] = []
    y_all: list[np.ndarray] = []

    for road_id in road_ids:
        if road_id not in series.index.get_level_values(0):
            continue
        segment = series.loc[road_id].copy()
        if not isinstance(segment, pd.DataFrame):
            segment = pd.DataFrame([segment])
        for idx in range(window, len(segment)):
            x = segment.iloc[idx - window:idx][target_cols].to_numpy(dtype=float)
            y = segment.iloc[idx][target_cols].to_numpy(dtype=float)
            X_all.append(x)
            y_all.append(y)

    X = np.asarray(X_all, dtype=float)
    y = np.asarray(y_all, dtype=float)
    return X, y


def build_spatiotemporal_tensor(
    df: pd.DataFrame,
    feature_cols: list[str],
    road_col: str = "road_id",
    time_col: str = "timestamp",
    window: int = 12,
) -> np.ndarray:
    ordered = df.sort_values([time_col, road_col]).copy()
    road_ids = ordered[road_col].drop_duplicates().tolist()
    timestamps = ordered[time_col].drop_duplicates().tolist()
    tensor = np.zeros((len(timestamps), len(road_ids), len(feature_cols)), dtype=float)
    road_index = {road_id: idx for idx, road_id in enumerate(road_ids)}

    for ts in timestamps:
        time_slice = ordered[ordered[time_col] == ts].set_index(road_col)
        for road_id in road_ids:
            row = time_slice.loc[road_id] if road_id in time_slice.index else pd.Series(index=feature_cols, dtype=float)
            for i, col in enumerate(feature_cols):
                tensor[timestamps.index(ts), road_index[road_id], i] = float(row.get(col, 0.0))

    if window > 1:
        windows = np.zeros((len(timestamps) - window + 1, window, len(road_ids), len(feature_cols)), dtype=float)
        for i in range(len(timestamps) - window + 1):
            windows[i] = tensor[i : i + window]
        return windows

    return tensor


def split_time_windows(df: pd.DataFrame, train_end: str, val_end: str, test_end: str, time_col: str = "timestamp") -> dict[str, pd.DataFrame]:
    df = df.copy()
    if time_col in df.columns:
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
    train = df[df[time_col] <= pd.Timestamp(train_end)]
    val = df[(df[time_col] > pd.Timestamp(train_end)) & (df[time_col] <= pd.Timestamp(val_end))]
    test = df[(df[time_col] > pd.Timestamp(val_end)) & (df[time_col] <= pd.Timestamp(test_end))]
    return {"train": train, "val": val, "test": test}
