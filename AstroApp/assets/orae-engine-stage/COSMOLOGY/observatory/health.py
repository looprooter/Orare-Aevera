"""Development-only live accuracy health report (optional, never modifies Core Engine)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.horizons_live import fetch_horizons_geocentric_ecliptic
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch


def observatory_live_enabled() -> bool:
    raw = os.environ.get("COSMOLOGY_OBSERVATORY_LIVE") or os.environ.get(
        "ORACLE_OBSERVATORY_LIVE", ""
    )
    return raw.lower() in ("1", "true", "yes")


def run_health_report(engine: CosmicEngine) -> dict[str, Any]:
    """
    Compare current engine state vs JPL Horizons (network required).

    Disabled unless COSMOLOGY_OBSERVATORY_LIVE=1 (legacy: ORACLE_OBSERVATORY_LIVE).
    """
    if not observatory_live_enabled():
        return {
            "enabled": False,
            "message": "Set COSMOLOGY_OBSERVATORY_LIVE=1 to enable live Horizons health checks",
        }

    utc_now = datetime.now(timezone.utc)
    t = mayan_seconds_since_epoch(utc_now)
    state = engine.compute_state(t)
    internal = {
        "sun": {
            "ecliptic_longitude_deg": state.sun.ecliptic_longitude_deg,
            "ecliptic_latitude_deg": state.sun.ecliptic_latitude_deg,
            "distance_au": state.sun.distance_au,
            "ra_deg": state.sun.ra_deg,
            "dec_deg": state.sun.dec_deg,
            "frame": state.sun.frame.value,
        },
        "moon": {
            "ecliptic_longitude_deg": state.moon.ecliptic_longitude_deg,
            "ecliptic_latitude_deg": state.moon.ecliptic_latitude_deg,
            "distance_au": state.moon.distance_au,
            "ra_deg": state.moon.ra_deg,
            "dec_deg": state.moon.dec_deg,
            "frame": state.moon.frame.value,
        },
    }

    bodies_report: list[dict[str, Any]] = []
    for body_id, key in (("10", "sun"), ("301", "moon")):
        ext = fetch_horizons_geocentric_ecliptic(body_id, utc_now)
        cc = compare_body(
            key,
            internal[key],
            ext,
            "NASA/JPL Horizons DE441 (live)",
            t,
        )
        bodies_report.append(cc)

    return {
        "enabled": True,
        "utc_iso": utc_now.isoformat(),
        "subsystem": "observatory",
        "core_engine_authoritative": True,
        "bodies": bodies_report,
        "summary": {
            b["body"]: {
                "longitude_error_deg": b["error_longitude_deg"],
                "frame_comparison": b.get("frame_comparison"),
            }
            for b in bodies_report
        },
    }
