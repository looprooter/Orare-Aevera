"""EVENT_GRAPHS — immutable event archive (storage only, no computation)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from CALENDAR.events.resolver.event_definition import RESOLVER_VERSION, BoundaryEvent

DEFAULT_COSMOLOGY_VERSION = "cosmology_v1"
DEFAULT_CALENDAR_MODEL_ID = "calendar_v1.0"

_GRAPH_REQUIRED_TOP = (
    "cosmology_version",
    "calendar_model_id",
    "resolver_version",
    "cycle_id",
    "horizon",
    "event_count",
    "events",
)
_EVENT_REQUIRED = ("cycle_id", "boundary_id", "mayan_atomic_s", "residual_error")


def graphs_package_root() -> Path:
    return Path(__file__).resolve().parent


def legacy_graphs_archive_root() -> Path:
    """Phase 3 bundle `cosmology_v1` — archived; canonical bundle is event_graph_v1-1."""
    from CALENDAR.models.versioning import LEGACY_EVENT_GRAPH_DIR

    return (
        graphs_package_root().parent.parent
        / "_archive"
        / "legacy_graphs"
        / LEGACY_EVENT_GRAPH_DIR
    )


def graphs_root(
    base: Path | None = None,
    *,
    event_graph_id: str | None = None,
) -> Path:
    """Resolve event graph bundle directory (event_graph_vX-Y with legacy fallback)."""
    from CALENDAR.events.graphs.lifecycle import resolve_current_event_graph_id

    root = base if base is not None else graphs_package_root()
    graph_id = event_graph_id or resolve_current_event_graph_id(base=root)
    candidate = root / graph_id
    if candidate.is_dir():
        return candidate
    legacy = legacy_graphs_archive_root()
    if legacy.is_dir():
        return legacy
    return candidate


def cycle_graph_path(
    cycle_id: str,
    *,
    base: Path | None = None,
    event_graph_id: str | None = None,
) -> Path:
    return graphs_root(base, event_graph_id=event_graph_id) / f"{cycle_id}.json"


def _horizon_from_events(
    events: tuple[BoundaryEvent, ...],
) -> dict[str, float | None]:
    if not events:
        return {"t_start_mayan_atomic_s": None, "t_end_mayan_atomic_s": None}
    times = [e.mayan_atomic_s for e in events]
    return {
        "t_start_mayan_atomic_s": min(times),
        "t_end_mayan_atomic_s": max(times),
    }


def validate_graph_payload(data: dict[str, Any]) -> None:
    for key in _GRAPH_REQUIRED_TOP:
        if key not in data:
            raise ValueError(f"EVENT_GRAPH missing required field: {key}")
    horizon = data["horizon"]
    if not isinstance(horizon, dict):
        raise ValueError("EVENT_GRAPH horizon must be an object")
    for hk in ("t_start_mayan_atomic_s", "t_end_mayan_atomic_s"):
        if hk not in horizon:
            raise ValueError(f"EVENT_GRAPH horizon missing {hk}")
    if data["event_count"] != len(data["events"]):
        raise ValueError("EVENT_GRAPH event_count mismatch")
    for i, ev in enumerate(data["events"]):
        for key in _EVENT_REQUIRED:
            if key not in ev:
                raise ValueError(f"EVENT_GRAPH events[{i}] missing {key}")


def write_event_graph(
    cycle_id: str,
    events: tuple[BoundaryEvent, ...],
    *,
    cosmology_version: str = DEFAULT_COSMOLOGY_VERSION,
    calendar_model_id: str = DEFAULT_CALENDAR_MODEL_ID,
    resolver_version: str = RESOLVER_VERSION,
    horizon: dict[str, float] | None = None,
    base: Path | None = None,
) -> Path:
    path = cycle_graph_path(cycle_id, base=base)
    path.parent.mkdir(parents=True, exist_ok=True)
    horizon_meta = horizon if horizon is not None else _horizon_from_events(events)
    payload: dict[str, Any] = {
        "cosmology_version": cosmology_version,
        "calendar_model_id": calendar_model_id,
        "resolver_version": resolver_version,
        "cycle_id": cycle_id,
        "generated_at_utc_audit": datetime.now(timezone.utc).isoformat(),
        "horizon": horizon_meta,
        "event_count": len(events),
        "events": [e.to_dict() for e in events],
        "rules": "Immutable ledger — events produced exclusively by EVENT_RESOLVER",
    }
    validate_graph_payload(payload)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def read_event_graph(
    cycle_id: str,
    *,
    base: Path | None = None,
    event_graph_id: str | None = None,
    validate: bool = True,
) -> tuple[BoundaryEvent, ...]:
    path = cycle_graph_path(cycle_id, base=base, event_graph_id=event_graph_id)
    data = json.loads(path.read_text(encoding="utf-8"))
    if validate:
        validate_graph_payload(data)
    return tuple(BoundaryEvent.from_dict(e) for e in data["events"])


def read_graph_metadata(
    cycle_id: str,
    *,
    base: Path | None = None,
    event_graph_id: str | None = None,
) -> dict[str, Any]:
    path = cycle_graph_path(cycle_id, base=base, event_graph_id=event_graph_id)
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_graph_payload(data)
    return data


def write_registry(
    cycle_ids: tuple[str, ...],
    *,
    cosmology_version: str = DEFAULT_COSMOLOGY_VERSION,
    calendar_model_id: str = DEFAULT_CALENDAR_MODEL_ID,
    resolver_version: str = RESOLVER_VERSION,
    base: Path | None = None,
) -> Path:
    root = graphs_root(base)
    root.mkdir(parents=True, exist_ok=True)
    path = root / "registry.json"
    payload: dict[str, Any] = {
        "cosmology_version": cosmology_version,
        "calendar_model_id": calendar_model_id,
        "resolver_version": resolver_version,
        "generated_at_utc_audit": datetime.now(timezone.utc).isoformat(),
        "cycles": {cid: f"{cid}.json" for cid in cycle_ids},
        "rules": "Storage only — events produced exclusively by EVENT_RESOLVER",
    }
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path
