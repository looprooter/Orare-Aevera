"""
Cosmic Engine HTTP API for AstroApp.

Three subsystems exposed:
  /state, /reference/*     — Core Engine
  /observatory/*           — Validation Layer (external references)
  /diagnostics/*           — Human-readable explanations

Run: poetry run uvicorn api.server:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.diagnostics.explain import explain_cosmic_state
from COSMOLOGY.diagnostics.serialize import cosmic_state_to_dict
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.health import run_health_report
from COSMOLOGY.observatory.runner import run_observatory_snapshot
from COSMOLOGY.observatory.snapshots import OBSERVATORY_SNAPSHOTS
from COSMOLOGY.reference.epochs import all_reference_epochs_dict, reference_epoch_to_dict
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.time.leap_seconds import leap_second_table_to_dict

from CALENDAR.runtime import get_calendar_api
from engine.runtime_interface import DevEngineRuntime

app = FastAPI(title="Cosmology_v1 API", version="3.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_engine = CosmicEngine(VSOP87Backend())
_dev_runtime = DevEngineRuntime()


def _dispatch_result(op: str, params: dict | None = None) -> dict:
    """Contract transport — unwrap engine dispatch envelope to HTTP result body."""
    envelope = _dev_runtime.query({"op": op, "params": params or {}})
    if envelope.get("status") != "ok":
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail=envelope.get("error", "engine error"))
    result = envelope.get("result")
    if not isinstance(result, dict):
        raise HTTPException(status_code=500, detail="invalid engine result")
    return result


@app.get("/health")
def health() -> dict:
    return _dispatch_result("health")


# ── Core Engine ──────────────────────────────────────────────────────────────

@app.get("/state")
def get_state(
    t: Optional[float] = Query(
        None,
        description="Seconds since Mayan Epoch (calendrical t=0). Omit for now.",
    ),
) -> dict:
    if t is None:
        t = mayan_seconds_since_epoch(datetime.now(timezone.utc))
    state = _engine.compute_state(t)
    return cosmic_state_to_dict(state)


@app.get("/cosmology/live")
def get_cosmology_live(
    t: Optional[float] = Query(
        None,
        description="Seconds since Mayan Epoch. Omit for device-now.",
    ),
    include_direct: bool = Query(
        False,
        description="Include raw Direct Metrics layer (debug).",
    ),
    include_derived: bool = Query(
        False,
        description="Include Derived Metrics layer (debug).",
    ),
) -> dict:
    params: dict = {}
    if t is not None:
        params["t"] = t
    if include_direct:
        params["include_direct"] = True
    if include_derived:
        params["include_derived"] = True
    return _dispatch_result("cosmology.live", params)


@app.get("/cosmology/metadata/fields")
def get_cosmology_field_metadata() -> dict:
    return _dispatch_result("cosmology.metadata.fields")


@app.get("/reference/epochs")
def list_reference_epochs() -> dict:
    return {"epochs": all_reference_epochs_dict()}


@app.get("/reference/epoch/{epoch_id}")
def get_reference_epoch(epoch_id: str) -> dict:
    return reference_epoch_to_dict(epoch_id)


@app.get("/reference/leap-seconds")
def get_leap_seconds() -> dict:
    return {"leap_seconds": leap_second_table_to_dict()}


# ── Observatory (Validation Layer) ───────────────────────────────────────────

@app.get("/observatory/snapshots")
def list_observatory_snapshots() -> dict:
    return {
        "subsystem": "observatory",
        "snapshots": [
            {
                "id": s.id,
                "label": s.label,
                "utc_iso": s.utc.isoformat(),
                "description": s.description,
            }
            for s in OBSERVATORY_SNAPSHOTS.values()
        ],
    }


@app.get("/observatory/snapshot/{snapshot_id}")
def get_observatory_snapshot(snapshot_id: str) -> dict:
    return run_observatory_snapshot(snapshot_id, _engine)


# Backward-compatible validation routes
@app.get("/validation/snapshots")
def list_validation_snapshots() -> dict:
    return list_observatory_snapshots()


@app.get("/validation/snapshot/{snapshot_id}")
def get_validation_snapshot(snapshot_id: str) -> dict:
    return _dispatch_result("validation.snapshot", {"snapshot_id": snapshot_id})


# ── Diagnostics Layer ────────────────────────────────────────────────────────

@app.get("/observatory/health")
def observatory_health() -> dict:
    return run_health_report(_engine)


@app.get("/diagnostics/state")
def get_diagnostics_state(
    t: Optional[float] = Query(None, description="Seconds since Mayan Epoch"),
) -> dict:
    if t is None:
        t = mayan_seconds_since_epoch(datetime.now(timezone.utc))
    state = _engine.compute_state(t)
    return explain_cosmic_state(state)


# ── Calendar (graph-driven, read-only) ───────────────────────────────────────

@app.get("/calendar/snapshot")
def calendar_snapshot(
    t: Optional[float] = Query(
        None,
        description="Seconds since Mayan Epoch. Omit for now.",
    ),
) -> dict:
    params: dict = {}
    if t is not None:
        params["t"] = t
    return _dispatch_result("calendar.snapshot", params)


@app.get("/calendar/month")
def calendar_month(
    zodiac_window_index: Optional[int] = Query(None, ge=0),
    t: Optional[float] = Query(None),
) -> dict:
    params: dict = {}
    if zodiac_window_index is not None:
        params["zodiac_window_index"] = zodiac_window_index
    if t is not None:
        params["t"] = t
    return _dispatch_result("calendar.month", params)


@app.get("/calendar/range")
def calendar_range(
    t_start: float = Query(..., description="Range start (mayan_atomic_s)"),
    t_end: float = Query(..., description="Range end (mayan_atomic_s)"),
    step_s: float = Query(86400.0, gt=0),
) -> dict:
    return get_calendar_api().range_query(t_start, t_end, step_s=step_s)


@app.get("/calendar/registry")
def calendar_registry() -> dict:
    return _dispatch_result("calendar.registry")


@app.get("/calendar/now")
def calendar_now() -> dict:
    return _dispatch_result("calendar.now")


@app.get("/calendar/ast")
def calendar_ast(
    t: float | None = Query(None, description="Mayan atomic seconds; defaults to live now"),
) -> dict:
    params: dict = {}
    if t is not None:
        params["t"] = t
    return _dispatch_result("calendar.ast", params)


@app.get("/calendar/navigate/month")
def calendar_navigate_month(
    zodiac_window_index: int = Query(..., ge=0),
    direction: int = Query(..., description="-1 previous, +1 next"),
) -> dict:
    return _dispatch_result(
        "calendar.navigate.month",
        {"zodiac_window_index": zodiac_window_index, "direction": direction},
    )


@app.get("/calendar/navigate/year")
def calendar_navigate_year(
    zodiac_window_index: int = Query(..., ge=0),
    direction: int = Query(..., description="-1 previous, +1 next"),
) -> dict:
    return _dispatch_result(
        "calendar.navigate.year",
        {"zodiac_window_index": zodiac_window_index, "direction": direction},
    )


from api.static_ui import mount_static_ui

mount_static_ui(app)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api.server:app", host="0.0.0.0", port=8000, reload=True)
