from __future__ import annotations


def evaluate_bottleneck_rule(volume: float, capacity: float) -> bool:
    vc_ratio = volume / (capacity / 2)
    return vc_ratio > 0.85
