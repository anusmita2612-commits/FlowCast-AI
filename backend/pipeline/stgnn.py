from __future__ import annotations

import numpy as np


def diffusion_conv(A: np.ndarray, X: np.ndarray) -> np.ndarray:
    """Perform row-normalised diffusion-style graph convolution over each node."""
    A = np.asarray(A, dtype=float)
    X = np.asarray(X, dtype=float)

    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError("A must be a square adjacency matrix.")
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    if X.shape[0] != A.shape[0]:
        raise ValueError("X must have one row per graph node.")

    A_normalized = A.copy()
    np.fill_diagonal(A_normalized, 0.0)
    degree = A_normalized.sum(axis=1, keepdims=True)
    degree = np.where(degree == 0.0, 1.0, degree)
    normalised = A_normalized / degree
    output = normalised @ X
    return output
