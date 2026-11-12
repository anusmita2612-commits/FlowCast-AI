from __future__ import annotations

import numpy as np


def linear_regression_numpy_gradient_descent(
    X: np.ndarray,
    y: np.ndarray,
    learning_rate: float = 0.01,
    epochs: int = 200,
) -> dict[str, object]:
    """Fit a linear regression baseline with NumPy gradient descent and stable feature scaling."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float).reshape(-1)

    if X.ndim == 1:
        X = X.reshape(-1, 1)
    if X.shape[0] != y.shape[0]:
        raise ValueError("X and y must contain the same number of samples.")

    n_samples, n_features = X.shape
    mean = X.mean(axis=0)
    std = X.std(axis=0)
    std = np.where(std == 0.0, 1.0, std)
    X_scaled = (X - mean) / std

    weights = np.zeros(n_features, dtype=float)
    bias = 0.0

    for _ in range(epochs):
        predictions = X_scaled @ weights + bias
        error = predictions - y
        grad_w = (2.0 / n_samples) * (X_scaled.T @ error)
        grad_b = (2.0 / n_samples) * error.sum()
        weights -= learning_rate * grad_w
        bias -= learning_rate * grad_b

    weights_original = weights / std
    bias_original = bias - np.sum(weights * (mean / std))
    predictions = X @ weights_original + bias_original
    loss = float(np.mean((predictions - y) ** 2))
    return {"weights": weights_original, "bias": float(bias_original), "loss": loss, "predictions": predictions}
