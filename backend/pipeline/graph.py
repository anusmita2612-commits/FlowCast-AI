from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    return 2 * radius_km * math.asin(math.sqrt(a))


def build_adjacency_matrix(segments: pd.DataFrame, k: int = 3, radius_km: float = 2.5, sigma: float = 1200.0) -> tuple[np.ndarray, list[dict[str, float | int | str]]]:
    """Construct a simple graph from segment coordinates and return adjacency + edge records."""
    coords = segments[["road_id", "latitude", "longitude"]].dropna().copy()
    n = len(coords)
    adj = np.zeros((n, n), dtype=float)
    edges: list[dict[str, float | int | str]] = []

    if n == 0:
        return adj, edges

    positions = coords[["latitude", "longitude"]].to_numpy()
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            d = haversine_km(float(positions[i, 0]), float(positions[i, 1]), float(positions[j, 0]), float(positions[j, 1]))
            if d <= radius_km or (k and j in np.argsort(np.linalg.norm(positions - positions[i], axis=1))[:k]):
                weight = math.exp(-(d ** 2) / (2 * sigma ** 2))
                adj[i, j] = weight
                edges.append({"source": coords.iloc[i]["road_id"], "target": coords.iloc[j]["road_id"], "distance_km": round(float(d), 4), "weight": float(weight)})
    return adj, edges
