# Priority value object — validates that value is one of the config-defined allowed_priorities
from __future__ import annotations

_allowed: list[str] = []


def configure(allowed: list[str]) -> None:
    """Inject allowed priorities from TriageConfig at startup."""
    global _allowed
    _allowed = allowed


def validate(value: str) -> str:
    if _allowed and value not in _allowed:
        raise ValueError(f"Priority '{value}' not in allowed list {_allowed}")
    return value
