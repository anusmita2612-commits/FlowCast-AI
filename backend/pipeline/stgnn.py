from __future__ import annotations

import numpy as np


def diffusion_conv(A: np.ndarray, X: np.ndarray) -> np.ndarray:
    """A simple diffusion-style graph convolution placeholder for the primary ST-GNN."""
    A = np.asarray(A, dtype=float)
    X = np.asarray(X, dtype=float)
    degree = A.sum(axis=1, keepdims=True) + 1e-8
    normalised = A / degree
    return normalised @ X
