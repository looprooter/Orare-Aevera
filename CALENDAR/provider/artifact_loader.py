"""
Phase 18D.3 — pure read-only artifact loader.

Loads frozen JSON only. No indexers, SWAS, projection, renderer, or EVENT_GRAPHS pipeline.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.indexer.dynamic.indexer import phase_label_at, season_label_at
from CALENDAR.models.artifacts.compile import artifact_dir, artifacts_root, verify_artifact_identity
from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.provider.artifact_purity import assert_artifact_compute_free


@dataclass(frozen=True)
class FrozenArtifactBundle:
    """In-memory read model for a frozen calendar artifact bundle."""

    artifact_id: str
    version: CalendarVersion
    root: Path
    manifest: dict[str, Any]
    index: dict[str, Any]
    registry: dict[str, Any]
    temporal_index: dict[str, Any]
    month_panels: dict[int, dict[str, Any]] = field(default_factory=dict)
    swas_snapshot: dict[str, Any] | None = None
    _event_graphs: dict[str, tuple[BoundaryEvent, ...]] = field(
        default_factory=dict, repr=False
    )

    @property
    def zodiac_window_count(self) -> int:
        return len(self.temporal_index.get("zodiac_window_map", []))

    def month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
        if zodiac_window_index not in self.month_panels:
            raise IndexError(f"month panel not in artifact: {zodiac_window_index}")
        return self.month_panels[zodiac_window_index]

    def event_graphs(self) -> dict[str, tuple[BoundaryEvent, ...]]:
        if not self._event_graphs:
            raise RuntimeError("event graphs not hydrated — loader bug")
        return self._event_graphs


def _deserialize_event_graphs(raw: dict[str, Any]) -> dict[str, tuple[BoundaryEvent, ...]]:
    graphs: dict[str, tuple[BoundaryEvent, ...]] = {}
    for cycle_id, events in raw.items():
        graphs[cycle_id] = tuple(BoundaryEvent.from_dict(e) for e in events)
    return graphs


def _zodiac_window_row_at(
    zodiac_window_map: list[dict[str, Any]],
    mayan_atomic_s: float,
) -> dict[str, Any] | None:
    for row in zodiac_window_map:
        start = row["start_mayan_atomic_s"]
        end = row["end_mayan_atomic_s"]
        if start <= mayan_atomic_s < end:
            return row
    return None


def _range_index_at(
    ranges: list[dict[str, Any]],
    mayan_atomic_s: float,
    *,
    start_key: str = "start_mayan_atomic_s",
    end_key: str = "end_mayan_atomic_s",
) -> dict[str, Any] | None:
    for row in ranges:
        if row[start_key] <= mayan_atomic_s < row[end_key]:
            return row
    return None


def frozen_graph_lookup(
    temporal_index: dict[str, Any],
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    mayan_atomic_s: float,
) -> dict[str, Any]:
    """Deterministic lookup from frozen temporal tables — no indexers."""
    zw_row = _zodiac_window_row_at(temporal_index["zodiac_window_map"], mayan_atomic_s)
    sy_row = _range_index_at(temporal_index.get("solar_year_ranges", []), mayan_atomic_s)
    epoch = temporal_index.get("epoch_segment")
    in_epoch = False
    if epoch is not None:
        in_epoch = (
            epoch["start_mayan_atomic_s"]
            <= mayan_atomic_s
            < epoch["end_mayan_atomic_s"]
        )

    calendar_solar_year_index: int | None
    if in_epoch:
        calendar_solar_year_index = 0
    elif sy_row is not None:
        calendar_solar_year_index = int(sy_row["calendar_solar_year_index"])
    else:
        calendar_solar_year_index = None

    lunar = event_graphs.get("lunar_phase", ())
    seasonal = event_graphs.get("seasonal", ())
    lunar_month_row = _range_index_at(
        temporal_index.get("lunar_month_ranges", []),
        mayan_atomic_s,
    )

    return {
        "mayan_atomic_s": mayan_atomic_s,
        "in_epoch_segment": in_epoch,
        "calendar_solar_year_index": calendar_solar_year_index,
        "solar_year_cycle_index": sy_row["cycle_index"] if sy_row else None,
        "lunar_month_index": lunar_month_row["cycle_index"] if lunar_month_row else None,
        "zodiac_sign": zw_row["sign"] if zw_row else None,
        "zodiac_window_index": zw_row["zodiac_window_index"] if zw_row else None,
        "season_label": season_label_at(seasonal, mayan_atomic_s) if seasonal else None,
        "lunar_phase_label": phase_label_at(lunar, mayan_atomic_s) if lunar else None,
    }


def frozen_calendar_snapshot(
    bundle: FrozenArtifactBundle,
    mayan_atomic_s: float,
) -> dict[str, Any]:
    """Build calendar snapshot from frozen JSON tables only."""
    lookup = frozen_graph_lookup(
        bundle.temporal_index,
        bundle.event_graphs(),
        mayan_atomic_s,
    )
    ti = bundle.temporal_index
    position = {
        "mayan_atomic_s": mayan_atomic_s,
        "calendar_model_id": ti["calendar_model_id"],
        "cosmology_version": ti["cosmology_version"],
        "active_solar_sign": lookup["zodiac_sign"],
        "active_season": lookup["season_label"],
        "lunar_phase_label": lookup["lunar_phase_label"],
        "metadata": {
            "calendar_solar_year_index": lookup["calendar_solar_year_index"],
            "in_epoch_segment": lookup["in_epoch_segment"],
            "solar_year_cycle_index": lookup["solar_year_cycle_index"],
            "lunar_month_index": lookup["lunar_month_index"],
            "zodiac_window_index": lookup["zodiac_window_index"],
        },
    }
    return {
        "mayan_atomic_s": mayan_atomic_s,
        "temporal_state": {
            "position": position,
            "structure": ti.get("structure"),
            "placeholder": False,
        },
        "lookup": lookup,
        "zodiac_window_index": lookup["zodiac_window_index"],
        "calendar_solar_year_index": lookup["calendar_solar_year_index"],
    }


def frozen_zodiac_window_index_at(
    bundle: FrozenArtifactBundle,
    mayan_atomic_s: float,
) -> int | None:
    row = _zodiac_window_row_at(bundle.temporal_index["zodiac_window_map"], mayan_atomic_s)
    return None if row is None else int(row["zodiac_window_index"])


def frozen_first_zodiac_window_in_year(
    bundle: FrozenArtifactBundle,
    calendar_solar_year_index: int,
) -> int | None:
    for row in bundle.temporal_index["zodiac_window_map"]:
        if row.get("calendar_solar_year_index") == calendar_solar_year_index:
            return int(row["zodiac_window_index"])
    return None


def load_frozen_artifact(
    artifact_id: str,
    *,
    artifacts_base: Path | None = None,
    expected_version: CalendarVersion | None = None,
) -> FrozenArtifactBundle:
    """
    Load a frozen artifact bundle — JSON file IO only.

    Requires registry.json and temporal_index.json (Phase 18D.3 purity bundle).
    """
    assert_artifact_compute_free("load_frozen_artifact")
    root = (artifacts_base or artifacts_root()) / artifact_id
    if not root.is_dir():
        raise FileNotFoundError(f"calendar artifact not found: {root}")

    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    index = json.loads((root / "index.json").read_text(encoding="utf-8"))
    verify_artifact_identity(
        manifest,
        folder_artifact_id=artifact_id,
        expected_version=expected_version,
    )
    version = expected_version or CalendarVersion.from_artifact_id(artifact_id)

    registry_path = root / "registry.json"
    temporal_path = root / "temporal_index.json"
    if not registry_path.is_file():
        raise FileNotFoundError(
            f"artifact {artifact_id!r} missing registry.json — rebuild with Phase 18D.3 compile"
        )
    if not temporal_path.is_file():
        raise FileNotFoundError(
            f"artifact {artifact_id!r} missing temporal_index.json — rebuild with Phase 18D.3 compile"
        )

    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    temporal_index = json.loads(temporal_path.read_text(encoding="utf-8"))
    swas_snapshot = None
    swas_path = root / "swas_snapshot.json"
    if swas_path.is_file():
        swas_snapshot = json.loads(swas_path.read_text(encoding="utf-8"))

    month_panels: dict[int, dict[str, Any]] = {}
    for zw_str, rel in index["panels"].items():
        panel_path = root / rel
        month_panels[int(zw_str)] = json.loads(panel_path.read_text(encoding="utf-8"))

    event_graphs = _deserialize_event_graphs(temporal_index.get("event_graphs", {}))

    return FrozenArtifactBundle(
        artifact_id=artifact_id,
        version=version,
        root=root,
        manifest=manifest,
        index=index,
        registry=registry,
        temporal_index=temporal_index,
        month_panels=month_panels,
        swas_snapshot=swas_snapshot,
        _event_graphs=event_graphs,
    )
