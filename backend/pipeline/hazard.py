from __future__ import annotations

import numpy as np


def focal_loss_binary(predictions: np.ndarray, targets: np.ndarray, gamma: float = 2.0, alpha: float = 0.75) -> float:
    """Compute binary focal loss with alpha weighting."""
    eps = 1e-8
    predictions = np.clip(predictions, eps, 1.0 - eps)
    ce = -(targets * np.log(predictions) + (1 - targets) * np.log(1 - predictions))
    p_t = predictions * targets + (1 - predictions) * (1 - targets)
    alpha_factor = alpha * targets + (1 - alpha) * (1 - targets)
    return float(np.mean(alpha_factor * np.power(1.0 - p_t, gamma) * ce))
