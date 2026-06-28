"""Canonical field metadata schema — presentation only, no calculations."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal

LayerOrigin = Literal["direct", "derived", "view_model"]
PlatformId = Literal["developer", "astronomy", "astrology"]


@dataclass(frozen=True)
class FieldMetadata:
    """Static semantic definition for an exposed observatory field."""

    id: str
    label: str
    description: str
    unit: str | None
    canonical_source: str | None
    family: str
    category: str
    layer: LayerOrigin
    is_human_scale: bool
    is_canonical: bool
    visible_in: tuple[str, ...]
    short_description: str | None = None
    examples: tuple[str, ...] | None = None
    related_fields: tuple[str, ...] | None = None
    display_priority: int | None = None
    interpretation: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["visible_in"] = list(self.visible_in)
        if self.examples is not None:
            out["examples"] = list(self.examples)
        if self.related_fields is not None:
            out["related_fields"] = list(self.related_fields)
        return out
