"""Tooltip payload builder — presentation only."""

from __future__ import annotations

from typing import Any

from COSMOLOGY.metadata.field_registry import get_field_metadata


def build_field_tooltip(field_id: str) -> dict[str, Any] | None:
    """Build a JSON-serializable tooltip payload for a registry field."""
    meta = get_field_metadata(field_id)
    if meta is None:
        return None
    return {
        "field_id": field_id,
        "label": meta["label"],
        "description": meta["description"],
        "short_description": meta.get("short_description"),
        "interpretation": meta.get("interpretation"),
        "unit": meta.get("unit"),
        "canonical_source": meta.get("canonical_source"),
        "examples": meta.get("examples"),
        "related_fields": meta.get("related_fields"),
        "family": meta.get("family"),
        "category": meta.get("category"),
        "layer": meta.get("layer"),
        "is_human_scale": meta.get("is_human_scale"),
        "is_canonical": meta.get("is_canonical"),
        "visible_in": meta.get("visible_in"),
        "display_priority": meta.get("display_priority"),
    }
