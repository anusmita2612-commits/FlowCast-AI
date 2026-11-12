from __future__ import annotations

import numpy as np


def linear_regression_numpy_gradient_descent(X: np.ndarray, y: np.ndarray, learning_rate: float = 0.01, epochs: int = 200) -> dict[str, object]:
    """A minimal NumPy gradient-descent baseline used for benchmarking."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n_samples, n_features = X.shape
    weights = np.zeros(n_features, dtype=float)
    bias = 0.0
    for _ in range(epochs):
        predictions = X @ weights + bias
        error = predictions - y
        grad_w = (2 / n_samples) * (X.T @ error)
        grad_b = (2 / n_samples) * error.sum()
        weights -= learning_rate * grad_w
        bias -= learning_rate * grad_b
    return {"weights": weights, "bias": bias, "loss": float(np.mean((X @ weights + bias - y) ** 2))}
