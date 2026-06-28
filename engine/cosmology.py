"""Direct COSMOLOGY engine access — internal to engine.query handlers only."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.diagnostics.serialize import cosmic_state_to_dict
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.metadata import get_all_field_metadata
from COSMOLOGY.output.pipeline import build_live_output, live_output_to_dict
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.validation.runner import run_validation_snapshot
from engine.entrypoint_guard import assert_engine_query_context

_engine: CosmicEngine | None = None


def _guard() -> None:
    assert_engine_query_context()


def _engine_instance() -> CosmicEngine:
    global _engine
    if _engine is None:
        _engine = CosmicEngine(VSOP87Backend())
    return _engine


def _resolve_t(t: float | None) -> float:
    if t is None:
        return mayan_seconds_since_epoch(datetime.now(timezone.utc))
    return t


def get_cosmology_state(t: float | None = None) -> dict[str, Any]:
    _guard()
    state = _engine_instance().compute_state(_resolve_t(t))
    return cosmic_state_to_dict(state)


def get_cosmology_live(
    t: float | None = None,
    *,
    include_direct: bool = False,
    include_derived: bool = False,
) -> dict[str, Any]:
    _guard()
    output = build_live_output(_engine_instance(), _resolve_t(t))
    return live_output_to_dict(
        output,
        include_direct=include_direct,
        include_derived=include_derived,
    )


def get_cosmology_field_metadata() -> dict[str, Any]:
    _guard()
    fields = get_all_field_metadata()
    return {
        "registry": "cosmology_field_metadata_v2",
        "count": len(fields),
        "fields": fields,
    }


def get_validation_snapshot(snapshot_id: str) -> dict[str, Any]:
    _guard()
    return run_validation_snapshot(snapshot_id, _engine_instance())
