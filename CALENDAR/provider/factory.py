"""
Phase 13 — single runtime calendar selection point.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Literal

from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
from CALENDAR.provider.interface import CalendarProvider
from CALENDAR.provider.memory_cache import MemoryCacheBackend

CalendarMode = Literal["live", "artifact"]
_ENV_MODE = "ORACLE_CALENDAR_MODE"


def resolve_calendar_mode(
    mode: CalendarMode | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> CalendarMode:
    """Single mode resolution: explicit arg → env → SETTINGS → default live."""
    if mode is not None:
        return mode
    env_map = env if env is not None else os.environ
    if _ENV_MODE in env_map:
        raw = env_map[_ENV_MODE].strip().lower()
        if raw not in ("live", "artifact"):
            raise ValueError(
                f"{_ENV_MODE} must be 'live' or 'artifact', got {raw!r}"
            )
        return raw  # type: ignore[return-value]
    from CALENDAR.config.calendar_settings import SETTINGS

    return SETTINGS.mode  # type: ignore[return-value]


def create_calendar_provider(
    *,
    mode: CalendarMode | None = None,
    version: CalendarVersion | None = None,
    engine: CalendarLiveEngine | None = None,
    artifacts_base: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> CalendarProvider:
    """
    Central factory — application chooses calendar once; all consumers share provider.
    """
    resolved = resolve_calendar_mode(mode, env=env)
    ver = version or CalendarVersion.default()

    if resolved == "artifact":
        if version is not None:
            return ArtifactDiskBackend(
                version=ver,
                artifact_id=ver.artifact_id,
                artifacts_base=artifacts_base,
            )
        return ArtifactDiskBackend(use_current=True, artifacts_base=artifacts_base)
    return MemoryCacheBackend(engine=engine, version=ver)
