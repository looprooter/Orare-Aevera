"""Generation horizon constants — Mayan atomic seconds."""

from __future__ import annotations

from datetime import datetime, timezone

from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

# Mayan Epoch (t = 0)
HORIZON_START_MAYAN_ATOMIC_S: float = 0.0

# 2050-01-01 00:00:00 UTC (audit reference only)
HORIZON_END_UTC = datetime(2050, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
HORIZON_END_MAYAN_ATOMIC_S: float = mayan_seconds_since_epoch(HORIZON_END_UTC)

PRIMARY_GRAPH_CYCLES: tuple[str, ...] = ("solar_zodiac", "seasonal", "lunar_phase")

# Solver residual tolerance for graph validation (degrees)
RESIDUAL_TOLERANCE_DEG: float = 0.01

# Minimum NM→NM interval sanity bound (seconds) — not a mean-period assumption
MIN_LUNAR_SYNODIC_S: float = 25.0 * 86400.0

ADVANCE_AFTER_EVENT_S: float = 1.0
