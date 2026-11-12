from __future__ import annotations

import numpy as np
import pandas as pd


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["hour"] = pd.to_datetime(out["timestamp"]).dt.hour
    out["day_of_week"] = pd.to_datetime(out["timestamp"]).dt.dayofweek
    out["hour_sin"] = np.sin(2 * np.pi * out["hour"] / 24)
    out["hour_cos"] = np.cos(2 * np.pi * out["hour"] / 24)
    out["dow_sin"] = np.sin(2 * np.pi * out["day_of_week"] / 7)
    out["dow_cos"] = np.cos(2 * np.pi * out["day_of_week"] / 7)
    out["weekend"] = out["day_of_week"].isin([5, 6]).astype(int)
    out["peak_hour"] = out["hour"].between(7, 9) | out["hour"].between(16, 18)
    return out


def add_lag_and_rolling_features(df: pd.DataFrame, road_col: str = "road_id", time_col: str = "timestamp") -> pd.DataFrame:
    out = df.sort_values([road_col, time_col]).copy()
    for target in ["traffic_volume", "avg_speed", "occupancy"]:
        if target in out.columns:
            for lag in [1, 2, 48]:
                out[f"{target}_lag_{lag}"] = out.groupby(road_col)[target].shift(lag)
            for window in [4, 8]:
                out[f"{target}_rolling_mean_{window}"] = out.groupby(road_col)[target].transform(lambda s: s.shift(1).rolling(window, min_periods=1).mean())
                out[f"{target}_rolling_std_{window}"] = out.groupby(road_col)[target].transform(lambda s: s.shift(1).rolling(window, min_periods=1).std().fillna(0.0))
    if "traffic_volume" in out.columns and "avg_speed" in out.columns:
        out["vc_ratio"] = out["traffic_volume"] / (out.get("road_capacity", 1) / 2)
        out["speed_delta"] = out.groupby(road_col)["avg_speed"].diff(1)
    return out
