"""Serialize Direct Metrics for API transport."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from COSMOLOGY.output.direct.types import BodyDirectMetrics, DirectMetrics


def body_direct_to_dict(body: BodyDirectMetrics) -> dict[str, Any]:
    return asdict(body)


def direct_metrics_to_dict(metrics: DirectMetrics) -> dict[str, Any]:
    return {
        "layer": "direct_metrics",
        "pipeline": "cosmology_live_v1",
        "t": metrics.t,
        "julian_date": metrics.julian_date,
        "tt_seconds_since_j2000": metrics.tt_seconds_since_j2000,
        "time": metrics.time,
        "sun": body_direct_to_dict(metrics.sun),
        "moon": body_direct_to_dict(metrics.moon),
        "earth": body_direct_to_dict(metrics.earth),
        "planets": {k: body_direct_to_dict(v) for k, v in metrics.planets.items()},
        "lunar_phase_deg": metrics.lunar_phase_deg,
        "lunar_nodes": metrics.lunar_nodes,
        "orientation": metrics.orientation,
        "longitude_frames": metrics.longitude_frames,
        "jd_audit": metrics.jd_audit,
        "lunar_pipeline": metrics.lunar_pipeline,
        "additive": metrics.additive,
    }
