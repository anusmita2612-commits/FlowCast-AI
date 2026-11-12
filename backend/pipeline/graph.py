from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    return 2 * radius_km * math.asin(math.sqrt(a))


def _ring_order(segments: pd.DataFrame) -> pd.DataFrame:
    coords = segments[["road_id", "latitude", "longitude"]].dropna().copy().reset_index(drop=True)
    if coords.empty:
        return coords
    centroid = coords[["latitude", "longitude"]].mean()
    coords["angle"] = np.arctan2(coords["latitude"] - centroid["latitude"], coords["longitude"] - centroid["longitude"])
    return coords.sort_values(["angle", "road_id"]).reset_index(drop=True)


def build_adjacency_matrix(
    segments: pd.DataFrame,
    k: int = 3,
    radius_km: float = 2.5,
    sigma: float = 1200.0,
) -> tuple[np.ndarray, list[dict[str, float | int | str]]]:
    """Build a deterministic directed adjacency matrix for the corridor graph."""
    coords = _ring_order(segments)
    n = len(coords)
    adj = np.zeros((n, n), dtype=float)
    edges: list[dict[str, float | int | str]] = []

    if n == 0:
        return adj, edges

    distances = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            d = haversine_km(
                float(coords.iloc[i]["latitude"]),
                float(coords.iloc[i]["longitude"]),
                float(coords.iloc[j]["latitude"]),
                float(coords.iloc[j]["longitude"]),
            )
            distances[i, j] = d

    for i in range(n):
        nearest = np.argsort(distances[i])
        candidate_js = set(nearest[: min(k, n - 1)])
        for j in range(n):
            if i == j:
                continue
            d = float(distances[i, j])
            if d <= radius_km or j in candidate_js:
                weight = math.exp(-(d ** 2) / (2 * sigma ** 2))
                adj[i, j] = weight
                edges.append(
                    {
                        "source": coords.iloc[i]["road_id"],
                        "target": coords.iloc[j]["road_id"],
                        "distance_km": round(d, 4),
                        "weight": float(weight),
                    }
                )

    return adj, edges


def build_graph(segments: pd.DataFrame, k: int = 3, radius_km: float = 2.5, sigma: float = 1200.0) -> tuple[np.ndarray, pd.DataFrame, list[dict[str, float | int | str]]]:
    coords = _ring_order(segments)
    adj, edges = build_adjacency_matrix(coords, k=k, radius_km=radius_km, sigma=sigma)
    return adj, coords, edges


def save_adjacency_matrix(path: str | Path, adjacency: np.ndarray) -> Path:
    folder = Path(path).parent
    folder.mkdir(parents=True, exist_ok=True)
    np.save(path, adjacency)
    return Path(path)
