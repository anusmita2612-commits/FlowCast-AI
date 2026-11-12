from __future__ import annotations


def recommend_action(condition: str) -> dict[str, str | float]:
    return {
        "action": condition,
        "reason": "Based on projected congestion and risk indicators.",
        "confidence": 0.82,
    }
