"""
Frozen calendar artifact — compiled calendar_vX-Y-Z bundle (Phase 12).

Immutable production snapshot: indexer + SWAS + precomputed month panels.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from CALENDAR.indexer.dynamic.lookup import calendar_solar_year_index_at
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.models.versioning import DEFAULT_ARTIFACT_ID
from CALENDAR.models.calendar_live import CalendarLiveEngine
from CALENDAR.api.month_panel import build_month_panel
from CALENDAR.state.compiled_cache import build_compiled_cache
from CALENDAR.state.cache import CalendarCache


def artifacts_root() -> Path:
    return Path(__file__).resolve().parent


def artifact_dir(artifact_id: str) -> Path:
    return artifacts_root() / artifact_id


@dataclass
class CalendarArtifact:
    """Loaded frozen calendar bundle."""

    artifact_id: str
    version: CalendarVersion
    manifest: dict[str, Any]
    month_panels: dict[int, dict[str, Any]] = field(default_factory=dict)
    registry: dict[str, Any] | None = None
    temporal_index: dict[str, Any] | None = None
    swas_snapshot: dict[str, Any] | None = None
    cache: CalendarCache | None = None

    def month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        if zodiac_window_index not in self.month_panels:
            raise IndexError(f"month panel not in artifact: {zodiac_window_index}")
        return self.month_panels[zodiac_window_index]


def build_frozen_registry_summary(
    cache: CalendarCache,
    *,
    version: CalendarVersion | None = None,
    source_kind: str = "artifact",
) -> dict[str, Any]:
    """Precompute registry_summary payload at artifact build time only."""
    dynamic = cache.dynamic_registry
    calendar = cache.calendar_registry
    assert dynamic is not None
    assert calendar is not None
    windows = []
    for i, w in enumerate(dynamic.zodiac_windows):
        mid = (w.start.mayan_atomic_s + w.end.mayan_atomic_s) * 0.5
        windows.append(
            {
                "zodiac_window_index": i,
                "cycle_index": w.cycle_index,
                "sign": w.sign,
                "start_mayan_atomic_s": w.start.mayan_atomic_s,
                "end_mayan_atomic_s": w.end.mayan_atomic_s,
                "calendar_solar_year_index": calendar_solar_year_index_at(
                    dynamic,
                    mid,
                    calendar_registry=calendar,
                ),
            }
        )
    epoch = calendar.epoch_segment
    return {
        "calendar_model_id": dynamic.calendar_model_id,
        "cosmology_version": dynamic.cosmology_version,
        "calendar_spec_id": calendar.calendar_spec_id,
        "epoch_segment": (
            {
                "start_mayan_atomic_s": epoch.start_mayan_atomic_s,
                "end_mayan_atomic_s": epoch.end_mayan_atomic_s,
            }
            if epoch
            else None
        ),
        "solar_year_count": len(dynamic.solar_years),
        "zodiac_window_count": len(dynamic.zodiac_windows),
        "lunar_month_count": len(dynamic.lunar_months),
        "calendar_day_count": len(calendar.calendar_days),
        "zodiac_windows": windows,
    }


def build_temporal_index(cache: CalendarCache) -> dict[str, Any]:
    """Precompute temporal lookup tables at artifact build time only."""
    dynamic = cache.dynamic_registry
    calendar = cache.calendar_registry
    assert dynamic is not None
    assert calendar is not None
    zodiac_window_map = []
    for i, w in enumerate(dynamic.zodiac_windows):
        mid = (w.start.mayan_atomic_s + w.end.mayan_atomic_s) * 0.5
        zodiac_window_map.append(
            {
                "zodiac_window_index": i,
                "cycle_index": w.cycle_index,
                "sign": w.sign,
                "start_mayan_atomic_s": w.start.mayan_atomic_s,
                "end_mayan_atomic_s": w.end.mayan_atomic_s,
                "calendar_solar_year_index": calendar_solar_year_index_at(
                    dynamic,
                    mid,
                    calendar_registry=calendar,
                ),
            }
        )
    solar_year_ranges = [
        {
            "cycle_index": y.cycle_index,
            "start_mayan_atomic_s": y.start.mayan_atomic_s,
            "end_mayan_atomic_s": y.end.mayan_atomic_s,
            "calendar_solar_year_index": y.cycle_index + 1,
        }
        for y in dynamic.solar_years
    ]
    lunar_month_ranges = [
        {
            "cycle_index": m.cycle_index,
            "start_mayan_atomic_s": m.start_mayan_atomic_s,
            "end_mayan_atomic_s": m.end_mayan_atomic_s,
        }
        for m in dynamic.lunar_months
    ]
    epoch = calendar.epoch_segment
    epoch_segment = (
        {
            "start_mayan_atomic_s": epoch.start_mayan_atomic_s,
            "end_mayan_atomic_s": epoch.end_mayan_atomic_s,
        }
        if epoch
        else None
    )
    event_graphs = {
        cycle_id: [event.to_dict() for event in events]
        for cycle_id, events in cache.event_graphs.items()
    }
    structure = cache.structure.to_dict() if cache.structure is not None else None
    return {
        "calendar_model_id": cache.calendar_model_id,
        "cosmology_version": cache.cosmology_version,
        "zodiac_window_map": zodiac_window_map,
        "solar_year_ranges": solar_year_ranges,
        "lunar_month_ranges": lunar_month_ranges,
        "epoch_segment": epoch_segment,
        "event_graphs": event_graphs,
        "structure": structure,
        "month_lookup": zodiac_window_map,
        "mayan_time_buckets": [],
        "now_snapshots": [],
    }


def build_swas_snapshot(cache: CalendarCache) -> dict[str, Any]:
    """Certification reference metadata — written at build time, not recomputed at runtime."""
    assert cache.compiled is not None
    compiled = cache.compiled
    return {
        "compiled_cache_key": compiled.cache_key,
        "zodiac_window_indices": list(compiled.zodiac_window_indices),
        "swas_week_count": len(compiled.swas_model.weeks),
        "certification_reference_only": True,
    }


def verify_artifact_identity(
    manifest: dict[str, Any],
    *,
    folder_artifact_id: str,
    expected_version: CalendarVersion | None = None,
) -> None:
    """
    Ensure folder name and manifest agree on calendar identity (Phase 13).

    Raises ValueError when artifact metadata does not match folder identity.
    """
    manifest_id = manifest.get("artifact_id")
    if manifest_id != folder_artifact_id:
        raise ValueError(
            f"artifact folder {folder_artifact_id!r} does not match "
            f"manifest artifact_id {manifest_id!r}"
        )
    version = expected_version or CalendarVersion.from_artifact_id(folder_artifact_id)
    if manifest_id != version.artifact_id:
        raise ValueError(
            f"manifest artifact_id {manifest_id!r} != expected {version.artifact_id!r}"
        )
    if not version.matches_manifest(manifest):
        raise ValueError(
            f"manifest axes do not match CalendarVersion {version.to_dict()!r}: "
            f"event_graph_id={manifest.get('event_graph_id')!r}, "
            f"calendar_engine_version={manifest.get('calendar_engine_version')!r}"
        )


def compile_calendar_artifact(
    *,
    artifact_id: str = DEFAULT_ARTIFACT_ID,
    graphs_base: Path | None = None,
) -> CalendarArtifact:
    """Run full live pipeline once and materialize month panels."""
    version = CalendarVersion.from_artifact_id(artifact_id)
    engine = CalendarLiveEngine(graphs_base=graphs_base)
    cache = engine.load_cache_from_graphs(precompile_swas=True)
    assert cache.calendar_registry is not None
    assert cache.dynamic_registry is not None
    assert cache.compiled is not None

    month_panels: dict[int, dict[str, Any]] = {}
    compiled = cache.compiled
    window_count = len(cache.dynamic_registry.zodiac_windows)
    for zw in range(window_count):
        month_panels[zw] = build_month_panel(
            cache.dynamic_registry,
            cache.calendar_registry,
            cache.event_graphs,
            zw,
            swas_model=compiled.swas_model,
            panel_projection=compiled.panel_projection,
            ecl_model=compiled.ecl_model,
            zodiac_window_indices=compiled.zodiac_window_indices,
        )

    event_resolver_axis = version.event_graph.split("-")[-1]
    manifest = {
        "artifact_id": artifact_id,
        "artifact_format_version": 2,
        "cosmology_version": cache.cosmology_version,
        "event_graph_id": version.event_graph_id,
        "calendar_engine_version": int(version.calendar),
        "compiled_cache_key": cache.compiled.cache_key,
        "swas_week_count": len(cache.compiled.swas_model.weeks),
        "zodiac_window_count": len(compiled.zodiac_window_indices),
        "month_panel_count": len(month_panels),
        "indexer_id": cache.calendar_registry.metadata.get("indexer"),
        "calendar_spec_id": cache.calendar_registry.calendar_spec_id,
        "cosmology_engine_version": version.cosmology,
        "event_resolver_version": event_resolver_axis,
        "calendar_engine_version_axis": version.calendar,
        "purity_bundle": True,
    }

    registry = build_frozen_registry_summary(cache, version=version)
    temporal_index = build_temporal_index(cache)
    swas_snapshot = build_swas_snapshot(cache)

    return CalendarArtifact(
        artifact_id=artifact_id,
        version=version,
        manifest=manifest,
        cache=cache,
        month_panels=month_panels,
        registry=registry,
        temporal_index=temporal_index,
        swas_snapshot=swas_snapshot,
    )


def write_calendar_artifact(
    artifact: CalendarArtifact,
    *,
    output_dir: Path | None = None,
) -> Path:
    """Persist artifact manifest + precomputed month panels to disk."""
    root = output_dir or artifact_dir(artifact.artifact_id)
    root.mkdir(parents=True, exist_ok=True)
    panels_dir = root / "month_panels"
    panels_dir.mkdir(exist_ok=True)

    (root / "manifest.json").write_text(
        json.dumps(artifact.manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    if artifact.registry is not None:
        (root / "registry.json").write_text(
            json.dumps(artifact.registry, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
    if artifact.temporal_index is not None:
        (root / "temporal_index.json").write_text(
            json.dumps(artifact.temporal_index, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
    if artifact.swas_snapshot is not None:
        (root / "swas_snapshot.json").write_text(
            json.dumps(artifact.swas_snapshot, indent=2, default=str) + "\n",
            encoding="utf-8",
        )

    for zw, panel in artifact.month_panels.items():
        (panels_dir / f"{zw:04d}.json").write_text(
            json.dumps(panel, indent=2, default=str) + "\n",
            encoding="utf-8",
        )

    index = {
        "artifact_id": artifact.artifact_id,
        "panels": {str(zw): f"month_panels/{zw:04d}.json" for zw in sorted(artifact.month_panels)},
    }
    (root / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return root


def load_calendar_artifact(
    artifact_id: str = DEFAULT_ARTIFACT_ID,
    *,
    artifacts_base: Path | None = None,
    expected_version: CalendarVersion | None = None,
) -> CalendarArtifact:
    """Load frozen artifact — pure JSON ingestion (Phase 18D.3)."""
    from CALENDAR.provider.artifact_loader import load_frozen_artifact

    bundle = load_frozen_artifact(
        artifact_id,
        artifacts_base=artifacts_base,
        expected_version=expected_version,
    )
    return CalendarArtifact(
        artifact_id=bundle.artifact_id,
        version=bundle.version,
        manifest=bundle.manifest,
        month_panels=bundle.month_panels,
        registry=bundle.registry,
        temporal_index=bundle.temporal_index,
        swas_snapshot=bundle.swas_snapshot,
        cache=None,
    )
