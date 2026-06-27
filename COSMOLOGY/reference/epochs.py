"""Permanent reference-epoch database (time anchors + roles)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000
from COSMOLOGY.time.scales import compute_time_scales
from COSMOLOGY.utils.constants import (
    J2000_JD,
    J2000_TT_LABEL,
    MAYAN_EPOCH,
    WINTER_SOLSTICE_2012_UTC,
)


class EpochRole(str, Enum):
    MATHEMATICAL_ORIGIN = "mathematical_origin"
    CALENDRICAL_ANCHOR = "calendrical_anchor"
    ASTRONOMICAL_EVENT = "astronomical_event"
    VALIDATION_EVENT = "validation_event"


@dataclass(frozen=True)
class ReferenceEpoch:
    id: str
    label: str
    role: EpochRole
    utc: datetime | None
    description: str
    source: str
    external_data_file: str | None = None

    def time_scales_at_epoch(self) -> dict[str, Any]:
        """Compute all time scales. UTC-bearing epochs use leap-second table at boundary."""
        if self.utc is None:
            return {
                "utc_iso": None,
                "note": "TT-only mathematical origin; no civil UTC instant",
                "jd_tt": J2000_JD,
                "tt_label": J2000_TT_LABEL,
                "tt_seconds_since_j2000": 0.0,
            }

        t = mayan_seconds_since_epoch(self.utc)
        scales = compute_time_scales(t)
        return {
            "utc_iso": self.utc.isoformat(),
            "tai_iso": scales.tai_iso,
            "tt_iso": scales.tt_iso,
            "tdb_iso": scales.tdb_iso,
            "t_mayan_atomic_s": t,
            "tt_seconds_since_j2000": tt_seconds_since_j2000(t),
            "jd_utc": scales.jd_utc,
            "jd_tt": scales.jd_tt,
            "jd_tdb": scales.jd_tdb,
            "offsets": {
                "tai_minus_utc_seconds": scales.tai_minus_utc_seconds,
                "tt_minus_tai_seconds": scales.tt_minus_tai_seconds,
                "tdb_minus_tt_seconds": scales.tdb_minus_tt_seconds,
            },
        }


J2000 = ReferenceEpoch(
    id="j2000",
    label="J2000.0",
    role=EpochRole.MATHEMATICAL_ORIGIN,
    utc=None,
    description=(
        "Fundamental astronomical origin: 2000-01-01 12:00:00 TT. "
        "All VSOP87, precession, and nutation series are referenced here."
    ),
    source="IAU definition; JD 2451545.0 TT",
)

MAYAN_EPOCH_REF = ReferenceEpoch(
    id="oracle_epoch",
    label="Mayan Epoch",
    role=EpochRole.CALENDRICAL_ANCHOR,
    utc=MAYAN_EPOCH,
    description=(
        "Symbolic Cosmology_v1 calendrical anchor. t = 0 for Mayan atomic time. "
        "Does NOT redefine J2000 as the ephemeris origin."
    ),
    source="Cosmology_v1 specification",
)

WINTER_SOLSTICE_2012 = ReferenceEpoch(
    id="winter_solstice_2012",
    label="December 2012 Winter Solstice",
    role=EpochRole.ASTRONOMICAL_EVENT,
    utc=WINTER_SOLSTICE_2012_UTC,
    description=(
        "Exact geocentric apparent ecliptic winter solstice (Sun λ = 270°). "
        "JPL Horizons DE430/441 interpolation: 2012-12-21 11:11:37.627 UTC."
    ),
    source="NASA/JPL Horizons (Sun ecliptic longitude = 270°)",
)

BLUE_MOON_2026 = ReferenceEpoch(
    id="blue_moon_2026",
    label="Blue Moon Validation Event",
    role=EpochRole.VALIDATION_EVENT,
    utc=datetime(2026, 5, 31, 8, 45, 12, 463000, tzinfo=timezone.utc),
    description=(
        "Full Moon syzygy (Moon − Sun = 180°). UTC from JPL Horizons 1-minute bracket "
        "linear interpolation (see blue_moon_timestamp_provenance.json). "
        "Not minute-rounded almanac time (08:45)."
    ),
    source="NASA/JPL Horizons DE441 + EarthSky / AstroPixels",
    external_data_file="blue_moon_2026.json",
)


REFERENCE_EPOCHS: dict[str, ReferenceEpoch] = {
    J2000.id: J2000,
    MAYAN_EPOCH_REF.id: MAYAN_EPOCH_REF,
    WINTER_SOLSTICE_2012.id: WINTER_SOLSTICE_2012,
    BLUE_MOON_2026.id: BLUE_MOON_2026,
}


def reference_epoch_to_dict(epoch_id: str) -> dict[str, Any]:
    if epoch_id not in REFERENCE_EPOCHS:
        raise KeyError(f"Unknown reference epoch: {epoch_id}")
    ep = REFERENCE_EPOCHS[epoch_id]
    return {
        "id": ep.id,
        "label": ep.label,
        "role": ep.role.value,
        "description": ep.description,
        "source": ep.source,
        "external_data_file": ep.external_data_file,
        "time_scales": ep.time_scales_at_epoch(),
    }


def all_reference_epochs_dict() -> list[dict[str, Any]]:
    return [reference_epoch_to_dict(eid) for eid in REFERENCE_EPOCHS]
