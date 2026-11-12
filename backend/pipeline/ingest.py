from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_raw_frames(raw_dir: str | Path | None = None) -> dict[str, pd.DataFrame]:
    """Load the three CSV sources if they are present in the project data folder."""
    base_dir = Path(raw_dir) if raw_dir is not None else Path(__file__).resolve().parents[2] / "data" / "raw"
    frames: dict[str, pd.DataFrame] = {}
    for name in ["traffic_sensor_log.csv", "weather_observations.csv", "calendar_events.csv"]:
        file_path = base_dir / name
        if file_path.exists():
            frames[name] = pd.read_csv(file_path)
    return frames


def parse_weather_dates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], dayfirst=True, errors="coerce")
    return out


def parse_traffic_dates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce")
    if "time" in out.columns:
        out["timestamp"] = pd.to_datetime(out["date"].astype(str) + " " + out["time"].astype(str), errors="coerce")
    return out


def summarize_quality(raw_frames: dict[str, pd.DataFrame]) -> dict[str, int | str | list[str]]:
    traffic = raw_frames.get("traffic_sensor_log.csv")
    weather = raw_frames.get("weather_observations.csv")
    calendar = raw_frames.get("calendar_events.csv")
    summary: dict[str, int | str | list[str]] = {
        "traffic_rows": int(len(traffic)) if traffic is not None else 0,
        "weather_rows": int(len(weather)) if weather is not None else 0,
        "calendar_rows": int(len(calendar)) if calendar is not None else 0,
        "null_traffic_volume": int(traffic["traffic_volume"].isna().sum()) if traffic is not None and "traffic_volume" in traffic.columns else 0,
        "null_avg_speed": int(traffic["avg_speed"].isna().sum()) if traffic is not None and "avg_speed" in traffic.columns else 0,
        "null_occupancy": int(traffic["occupancy"].isna().sum()) if traffic is not None and "occupancy" in traffic.columns else 0,
        "duplicate_road_date_time": int(traffic.duplicated(subset=["road_id", "date", "time"]).sum()) if traffic is not None and {"road_id", "date", "time"}.issubset(traffic.columns) else 0,
        "negative_traffic_volume": int((pd.to_numeric(traffic["traffic_volume"], errors="coerce") < 0).sum()) if traffic is not None and "traffic_volume" in traffic.columns else 0,
        "speed_over_200": int((pd.to_numeric(traffic["avg_speed"], errors="coerce") > 200).sum()) if traffic is not None and "avg_speed" in traffic.columns else 0,
        "occupancy_over_100": int((pd.to_numeric(traffic["occupancy"], errors="coerce") > 100).sum()) if traffic is not None and "occupancy" in traffic.columns else 0,
        "blank_congestion_level": int(traffic["congestion_level"].isna().sum()) if traffic is not None and "congestion_level" in traffic.columns else 0,
        "weather_condition_labels": sorted(weather["weather_condition"].dropna().astype(str).str.strip().unique().tolist())[:10] if weather is not None and "weather_condition" in weather.columns else [],
        "temperature_nulls": int(weather["temperature"].isna().sum()) if weather is not None and "temperature" in weather.columns else 0,
        "visibility_nulls": int(weather["visibility"].isna().sum()) if weather is not None and "visibility" in weather.columns else 0,
    }
    return summary


def write_quality_report(report_path: str | Path, summary: dict[str, int | str | list[str]]) -> Path:
    output_path = Path(report_path)
    lines = [
        "# Data quality report",
        "",
        "## Source file inventory",
        f"- traffic_sensor_log.csv: {summary['traffic_rows']} rows",
        f"- weather_observations.csv: {summary['weather_rows']} rows",
        f"- calendar_events.csv: {summary['calendar_rows']} rows",
        "",
        "## Known defect counts",
        f"- Null `traffic_volume`: {summary['null_traffic_volume']}",
        f"- Null `avg_speed`: {summary['null_avg_speed']}",
        f"- Null `occupancy`: {summary['null_occupancy']}",
        f"- Duplicate `(road_id, date, time)`: {summary['duplicate_road_date_time']}",
        f"- Negative traffic volume: {summary['negative_traffic_volume']}",
        f"- Speed > 200: {summary['speed_over_200']}",
        f"- Occupancy > 100: {summary['occupancy_over_100']}",
        f"- Blank `congestion_level`: {summary['blank_congestion_level']}",
        f"- Null `temperature`: {summary['temperature_nulls']}",
        f"- Null `visibility`: {summary['visibility_nulls']}",
        "",
        "## Notes",
        "- Weather labels include mixed case and aliases; canonicalize labels before joining weather to traffic.",
        "- Weather observations use DD/MM/YYYY timestamps; the traffic log stores date and time in separate fields.",
        "- This report profiles source defects; it does not itself write a quarantine or cleaned dataset. Model preparation aligns timestamps, forward-fills predictor gaps using past values only, and masks unavailable targets. Database seeding separately reports duplicate and missing-key counts.",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path
