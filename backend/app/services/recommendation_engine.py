from __future__ import annotations


def recommend_action(condition: str) -> dict[str, str | float]:
    normalized = condition.strip().lower()

    if normalized in {"severe", "heavy"}:
        return {
            "action": "Reduce speed limit to 40 km/h and dispatch operations support.",
            "reason": "High volume-to-capacity pressure indicates elevated congestion risk.",
            "confidence": 0.9,
        }
    if normalized == "moderate":
        return {
            "action": "Activate signal timing optimization and monitor queue spillback.",
            "reason": "Volume is trending toward the corridor threshold without breaching it.",
            "confidence": 0.78,
        }
    return {
        "action": "Maintain normal operations and continue standard monitoring.",
        "reason": "Current demand remains within the free-flow operating envelope.",
        "confidence": 0.72,
    }
