"""Direct Metrics — lossless live export of cosmology_v1 at time t."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class BodyDirectMetrics:
    name: str
    ecliptic_longitude_deg: float
    ecliptic_latitude_deg: float
    distance_au: float
    position_au: dict[str, float]
    velocity_au_per_day: dict[str, float] | None
    speed_au_per_day: float | None
    ra_deg: float
    dec_deg: float
    frame: str
    center: str
    ephemeris_source: str
    state_vector: dict[str, Any]


@dataclass(frozen=True)
class DirectMetrics:
    """Everything cosmology_v1 knows at instant t (live, not frozen)."""

    t: float
    julian_date: float
    tt_seconds_since_j2000: float
    time: dict[str, Any]
    sun: BodyDirectMetrics
    moon: BodyDirectMetrics
    earth: BodyDirectMetrics
    planets: dict[str, BodyDirectMetrics]
    lunar_phase_deg: float
    lunar_nodes: dict[str, float]
    orientation: dict[str, Any]
    longitude_frames: dict[str, Any]
    jd_audit: dict[str, Any]
    lunar_pipeline: dict[str, Any]
    additive: dict[str, Any] = field(default_factory=dict)
