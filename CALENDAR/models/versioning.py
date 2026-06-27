"""
Phase 12–13 — 3-axis calendar compilation versioning.

Engine axis values are sourced from CALENDAR.config.SETTINGS (Phase 15.5).
Release pointers remain registry-controlled (Phase 15).
"""

from __future__ import annotations

from CALENDAR.config.calendar_settings import SETTINGS
from CALENDAR.models.calendar_version import CalendarVersion

# Axis X — cosmology engine (from SETTINGS)
COSMOLOGY_AXIS_VERSION = int(SETTINGS.cosmology_version)
COSMOLOGY_ENGINE_ID = SETTINGS.cosmology_engine_id

# Axis Y — event resolver engine (from SETTINGS)
EVENT_GRAPH_AXIS_VERSION = int(SETTINGS.event_resolver_version)
EVENT_GRAPH_REVISION = int(SETTINGS.event_resolver_version)
EVENT_GRAPH_ID = SETTINGS.event_graph_lineage_id
LEGACY_EVENT_GRAPH_DIR = "cosmology_v1"

# Axis Z — calendar engine (from SETTINGS)
CALENDAR_ENGINE_VERSION = int(SETTINGS.calendar_engine_version)
SWAS_RECONCILER_VERSION = "11.18"

DEFAULT_ARTIFACT_ID = SETTINGS.calendar_lineage_id

LEGACY_CALENDAR_MODEL_ID = "calendar_v1.0"

DEFAULT_ARTIFACT_VERSION = CalendarVersion.default()

# Legacy alias
CalendarArtifactVersion = CalendarVersion


def parse_artifact_id(artifact_id: str) -> CalendarVersion:
    return CalendarVersion.from_artifact_id(artifact_id)


__all__ = [
    "CALENDAR_ENGINE_VERSION",
    "COSMOLOGY_AXIS_VERSION",
    "COSMOLOGY_ENGINE_ID",
    "CalendarArtifactVersion",
    "CalendarVersion",
    "DEFAULT_ARTIFACT_ID",
    "DEFAULT_ARTIFACT_VERSION",
    "EVENT_GRAPH_AXIS_VERSION",
    "EVENT_GRAPH_ID",
    "EVENT_GRAPH_REVISION",
    "LEGACY_CALENDAR_MODEL_ID",
    "LEGACY_EVENT_GRAPH_DIR",
    "SWAS_RECONCILER_VERSION",
    "parse_artifact_id",
]
