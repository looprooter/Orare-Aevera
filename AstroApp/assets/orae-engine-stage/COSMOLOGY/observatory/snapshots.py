"""Observatory snapshot registry — external measurement checkpoints only."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from COSMOLOGY.utils.constants import WINTER_SOLSTICE_2012_UTC


@dataclass(frozen=True)
class ObservatorySnapshot:
    """
    UTC instant for running Core Engine comparison.

    Authoritative body states live in DATA/validation/*.json and DATA/horizons/*.json
    (JPL Horizons, Swiss Ephemeris exports — never from Core Engine).
    """

    id: str
    label: str
    utc: datetime
    description: str
    external_data_file: str


BLUE_MOON_2026 = ObservatorySnapshot(
    id="blue_moon_2026",
    label="Blue Moon Validation Event",
    utc=datetime(2026, 5, 31, 8, 45, 12, 463000, tzinfo=timezone.utc),
    description=(
        "Full Moon checkpoint. External: JPL Horizons DE441 geocentric apparent ecliptic. "
        "Moon − Sun = 180°. Core Engine is measured, never recalibrated."
    ),
    external_data_file="blue_moon_2026.json",
)

WINTER_SOLSTICE_2012 = ObservatorySnapshot(
    id="winter_solstice_2012",
    label="December 2012 Winter Solstice",
    utc=WINTER_SOLSTICE_2012_UTC,
    description=(
        "Sun apparent ecliptic longitude = 270°. "
        "JPL Horizons DE430/441: 2012-12-21 11:11:37.627 UTC."
    ),
    external_data_file="winter_solstice_2012.json",
)


OBSERVATORY_SNAPSHOTS: dict[str, ObservatorySnapshot] = {
    BLUE_MOON_2026.id: BLUE_MOON_2026,
    WINTER_SOLSTICE_2012.id: WINTER_SOLSTICE_2012,
}
