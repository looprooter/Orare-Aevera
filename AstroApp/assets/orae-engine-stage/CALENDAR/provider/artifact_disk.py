"""
Phase 13 / 18D.3 — artifact calendar provider (disk-backed frozen bundle).

Pure read-only runtime: loads JSON via artifact_loader only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from CALENDAR.models.artifacts.registry import resolve_current_artifact_id
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.provider.artifact_loader import FrozenArtifactBundle, load_frozen_artifact
from CALENDAR.provider.artifact_purity import artifact_purity_guard
from CALENDAR.state.cache import CalendarCache


class ArtifactDiskBackend:
    """
    Frozen calendar_vX-Y-Z bundle — O(1) month panel lookup, no computation at load.
    """

    source_kind = "artifact"

    def __init__(
        self,
        *,
        version: CalendarVersion | None = None,
        artifact_id: str | None = None,
        use_current: bool = False,
        artifacts_base: Path | None = None,
    ) -> None:
        self._artifacts_base = artifacts_base
        if artifact_id is not None:
            resolved_id = artifact_id
        elif version is not None:
            resolved_id = version.artifact_id
        elif use_current:
            resolved_id = resolve_current_artifact_id(artifacts_base=artifacts_base)
        else:
            resolved_id = resolve_current_artifact_id(artifacts_base=artifacts_base)
        self._version = version or CalendarVersion.from_artifact_id(resolved_id)
        if self._version.artifact_id != resolved_id:
            self._version = CalendarVersion.from_artifact_id(resolved_id)
        with artifact_purity_guard():
            self._bundle = load_frozen_artifact(
                resolved_id,
                artifacts_base=artifacts_base,
                expected_version=self._version,
            )

    @property
    def version(self) -> CalendarVersion:
        return self._version

    @property
    def frozen_bundle(self) -> FrozenArtifactBundle:
        return self._bundle

    @property
    def cache(self) -> CalendarCache:
        """Artifact mode has no live CalendarCache — use frozen_bundle instead."""
        raise RuntimeError(
            "ArtifactDiskBackend is compute-free — cache is unavailable in artifact mode. "
            "Use frozen_bundle or registry_summary via PanelProvider."
        )

    @property
    def artifact_manifest(self) -> dict[str, Any]:
        return self._bundle.manifest

    def get_month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        return self._bundle.month_panel(zodiac_window_index)

    def version_metadata(self) -> dict[str, Any]:
        return {
            "source_kind": self.source_kind,
            **self._version.to_dict(),
            "compiled_cache_key": self._bundle.manifest.get("compiled_cache_key"),
            "month_panel_count": self._bundle.manifest.get("month_panel_count"),
            "manifest_verified": True,
        }


ArtifactCalendarProvider = ArtifactDiskBackend
