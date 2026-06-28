"""Canonical JSON serialization for deterministic WASM parity (Phase 25.C2)."""

from __future__ import annotations

import json
from typing import Any


def _normalize_value(obj: Any) -> Any:
    """Recursively normalize values for stable cross-runtime JSON encoding."""
    if isinstance(obj, float):
        if obj != obj or obj in (float("inf"), float("-inf")):
            raise ValueError("non-finite float values are not allowed in engine output")
        rounded = round(obj, 12)
        if rounded == int(rounded) and abs(rounded) < 1 << 53:
            return int(rounded)
        return rounded
    if isinstance(obj, dict):
        return {str(key): _normalize_value(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [_normalize_value(item) for item in obj]
    if isinstance(obj, tuple):
        return [_normalize_value(item) for item in obj]
    return obj


def canonicalize_json(obj: Any) -> str:
    """
    Produce compact, key-sorted JSON with stable float encoding.

    Equivalent policy to ``json.dumps(obj, sort_keys=True, separators=(",", ":"))``
    with additional float normalization for cross-platform determinism.
    """
    normalized = _normalize_value(obj)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
    )
