from __future__ import annotations

import json

import numpy as np
import pandas as pd


def clean_sensor_data(df: pd.DataFrame, expected_segments: int = 25) -> pd.DataFrame:
    """Basic cleaning pass matching the project specification.

    The function is intentionally robust and can be applied to synthetic or real
    Traffic sensor inputs. It deduplicates rows, applies outlier rules, reindexes
    to a segment x time grid and fills gaps using interpolation.
    """
    out = df.copy()
    if "road_id" not in out.columns:
        raise ValueError("Input data must include road_id")
    if "timestamp" not in out.columns:
        out["timestamp"] = pd.to_datetime(out["date"].astype(str) + " " + out["time"].astype(str), errors="coerce")

    out = out.sort_values(["road_id", "timestamp"]).drop_duplicates(subset=["road_id", "timestamp"], keep="last")

    for col in ["traffic_volume", "avg_speed", "occupancy"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")

    if "traffic_volume" in out.columns:
        out.loc[out["traffic_volume"] < 0, "traffic_volume"] = np.nan
    if "avg_speed" in out.columns:
        out.loc[out["avg_speed"] > 200, "avg_speed"] = np.nan
    if "occupancy" in out.columns:
        out.loc[out["occupancy"] > 100, "occupancy"] = np.nan

    if "congestion_level" in out.columns:
        out["congestion_level"] = out["congestion_level"].replace({"": np.nan})

    if "road_capacity" in out.columns and "traffic_volume" in out.columns:
        out["road_capacity"] = pd.to_numeric(out["road_capacity"], errors="coerce")
        out["vc_ratio"] = out["traffic_volume"] / (out["road_capacity"] / 2)
        mask = (out["congestion_level"].isna()) & (out["vc_ratio"].notna())
        out.loc[mask, "congestion_level"] = out.loc[mask, "vc_ratio"].apply(
            lambda x: "Severe" if x >= 1.0 else "Heavy" if x >= 0.8 else "Moderate" if x >= 0.5 else "Free-flow"
        )
    else:
        out["vc_ratio"] = np.nan

    if "vehicle_type_dist" in out.columns:
        parsed = out["vehicle_type_dist"].apply(lambda x: json.loads(x) if isinstance(x, str) and x.startswith("{") else {})
        for key, col in {"2w": "share_2w", "car": "share_car", "lcv": "share_lcv", "hcv": "share_hcv"}.items():
            out[col] = parsed.apply(lambda item: item.get(key, np.nan) if isinstance(item, dict) else np.nan)

    index = pd.MultiIndex.from_product(
        [sorted(out["road_id"].dropna().unique()), pd.date_range(start=out["timestamp"].min(), end=out["timestamp"].max(), freq="30min")],
        names=["road_id", "timestamp"],
    )
    out = out.set_index(["road_id", "timestamp"]).reindex(index).reset_index()

    for col in ["traffic_volume", "avg_speed", "occupancy"]:
        if col in out.columns:
            out[col] = out.groupby("road_id")[col].transform(lambda s: s.interpolate(method="linear", limit_direction="both"))
            out[col] = out.groupby("road_id")[col].transform(lambda s: s.fillna(s.median()))

    if "weather_condition" in out.columns:
        weather_map = {"rain": "Rain", "RAIN": "Rain", "rainy": "Rain", "clear": "Clear", "CLEAR": "Clear", "cloudy": "Cloudy", "fog": "Fog"}
        out["weather_condition"] = out["weather_condition"].astype(str).str.strip().str.replace(r"/+", "", regex=True)
        out["weather_condition"] = out["weather_condition"].replace(weather_map)

    if "congestion_level" in out.columns:
        vc_ratio = out.get("vc_ratio", pd.Series(np.nan, index=out.index))
        out["congestion_level"] = out["congestion_level"].fillna(
            vc_ratio.apply(lambda x: "Free-flow" if pd.isna(x) else ("Severe" if x >= 1.0 else "Heavy" if x >= 0.8 else "Moderate" if x >= 0.5 else "Free-flow"))
        )
    out["hour"] = out["timestamp"].dt.hour
    out["day_of_week"] = out["timestamp"].dt.dayofweek
    return out
