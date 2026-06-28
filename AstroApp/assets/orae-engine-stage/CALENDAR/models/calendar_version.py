"""
Phase 13 — explicit calendar identity object.

Avoids ad-hoc string concatenation for calendar_vX-Y-Z tokens.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_ARTIFACT_PATTERN = re.compile(
    r"^calendar_v(?P<cosmology>\d+)-(?P<graph>\d+)-(?P<calendar>\d+)"
    r"(?:\((?P<release>\d+)\))?$"
)


@dataclass(frozen=True)
class CalendarVersion:
    """
    Three-axis calendar identity.

    Example: cosmology="1", event_graph="1-1", calendar="12" → calendar_v1-1-12
    """

    cosmology: str
    event_graph: str
    calendar: str
    release: int | None = None

    @property
    def artifact_id(self) -> str:
        graph_axis = self.event_graph.split("-")[-1]
        base = f"calendar_v{self.cosmology}-{graph_axis}-{self.calendar}"
        if self.release is None:
            return base
        return f"{base}({self.release})"

    @property
    def base_artifact_id(self) -> str:
        graph_axis = self.event_graph.split("-")[-1]
        return f"calendar_v{self.cosmology}-{graph_axis}-{self.calendar}"

    @property
    def event_graph_id(self) -> str:
        return f"event_graph_v{self.event_graph}"

    @property
    def cosmology_engine_id(self) -> str:
        return f"cosmology_v{self.cosmology}"

    def to_dict(self) -> dict[str, str | int | None]:
        return {
            "cosmology": self.cosmology,
            "event_graph": self.event_graph,
            "calendar": self.calendar,
            "release": self.release,
            "artifact_id": self.artifact_id,
            "base_artifact_id": self.base_artifact_id,
            "event_graph_id": self.event_graph_id,
            "cosmology_engine_id": self.cosmology_engine_id,
        }

    @classmethod
    def from_artifact_id(cls, artifact_id: str) -> CalendarVersion:
        match = _ARTIFACT_PATTERN.match(artifact_id)
        if not match:
            raise ValueError(f"invalid calendar artifact id: {artifact_id!r}")
        cos = match.group("cosmology")
        graph_axis = match.group("graph")
        release_raw = match.group("release")
        return cls(
            cosmology=cos,
            event_graph=f"{cos}-{graph_axis}",
            calendar=match.group("calendar"),
            release=int(release_raw) if release_raw is not None else None,
        )

    @classmethod
    def default(cls) -> CalendarVersion:
        from CALENDAR.config.calendar_settings import SETTINGS

        return SETTINGS.calendar_version()

    def matches_manifest(self, manifest: dict) -> bool:
        """True when manifest axes match this version object."""
        if manifest.get("artifact_id") != self.artifact_id:
            return False
        if manifest.get("event_graph_id") != self.event_graph_id:
            return False
        engine = manifest.get("calendar_engine_version")
        if engine is not None and str(engine) != self.calendar:
            return False
        cos = manifest.get("cosmology_version", "")
        if cos and self.cosmology_engine_id not in str(cos) and not str(cos).endswith(self.cosmology):
            return False
        return True
