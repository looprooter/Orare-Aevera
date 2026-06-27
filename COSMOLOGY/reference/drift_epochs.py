"""Phase 11 drift validation epoch registry."""

from __future__ import annotations

from COSMOLOGY.observatory.snapshots import BLUE_MOON_2026
from COSMOLOGY.utils.constants import MAYAN_EPOCH

DRIFT_VALIDATION_EPOCHS: dict[str, dict[str, str]] = {
    "epoch_1600": {
        "label": "Historical 1600",
        "utc_iso": "1600-01-01T12:00:00+00:00",
        "utc_stamp": "1600-01-01 12:00",
        "year": "1600",
    },
    "epoch_1700": {
        "label": "Historical 1700",
        "utc_iso": "1700-01-01T12:00:00+00:00",
        "utc_stamp": "1700-01-01 12:00",
        "year": "1700",
    },
    "epoch_1800": {
        "label": "Historical 1800",
        "utc_iso": "1800-01-01T12:00:00+00:00",
        "utc_stamp": "1800-01-01 12:00",
        "year": "1800",
    },
    "epoch_1900": {
        "label": "Historical 1900",
        "utc_iso": "1900-01-01T12:00:00+00:00",
        "utc_stamp": "1900-01-01 12:00",
        "year": "1900",
        "legacy_horizons_file": "horizons_epoch_1900.json",
        "legacy_vectors_file": "epoch_1900.json",
    },
    "j2000": {
        "label": "J2000.0",
        "utc_iso": "2000-01-01T12:00:00+00:00",
        "utc_stamp": "2000-01-01 12:00",
        "year": "2000",
        "legacy_horizons_file": "horizons_j2000.json",
        "legacy_vectors_file": "j2000.json",
    },
    "oracle_epoch": {
        "label": "Mayan Epoch",
        "utc_iso": MAYAN_EPOCH.isoformat(),
        "utc_stamp": "2012-12-21 11:11:37",
        "year": "2012",
        "legacy_horizons_file": "horizons_oracle_epoch.json",
        "legacy_vectors_file": "oracle_epoch.json",
    },
    "blue_moon_2026": {
        "label": "Blue Moon 2026",
        "utc_iso": BLUE_MOON_2026.utc.isoformat(),
        "utc_stamp": "2026-05-31 08:45:12.463",
        "year": "2026",
        "legacy_horizons_file": "horizons_blue_moon_2026.json",
        "legacy_vectors_file": "blue_moon_2026.json",
    },
    "epoch_2030": {
        "label": "Near future 2030",
        "utc_iso": "2030-01-01T12:00:00+00:00",
        "utc_stamp": "2030-01-01 12:00",
        "year": "2030",
        "legacy_horizons_file": "horizons_epoch_2030.json",
        "legacy_vectors_file": "epoch_2030.json",
    },
    "epoch_2100": {
        "label": "Future 2100",
        "utc_iso": "2100-01-01T12:00:00+00:00",
        "utc_stamp": "2100-01-01 12:00",
        "year": "2100",
    },
    "epoch_2200": {
        "label": "Future 2200",
        "utc_iso": "2200-01-01T12:00:00+00:00",
        "utc_stamp": "2200-01-01 12:00",
        "year": "2200",
    },
    "epoch_2500": {
        "label": "Future 2500",
        "utc_iso": "2500-01-01T12:00:00+00:00",
        "utc_stamp": "2500-01-01 12:00",
        "year": "2500",
    },
    "epoch_3000": {
        "label": "Future 3000",
        "utc_iso": "3000-01-01T12:00:00+00:00",
        "utc_stamp": "3000-01-01 12:00",
        "year": "3000",
    },
}

DRIFT_BODIES_ANGLE = (
    "sun",
    "moon",
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

DRIFT_BODIES_VECTOR = (
    "mercury",
    "venus",
    "earth",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

DRIFT_BODIES_ALL = (
    "sun",
    "moon",
    "mercury",
    "venus",
    "earth",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

POSITION_THRESHOLDS_KM = (100, 1_000, 10_000, 100_000)

BARYCENTRIC_STABILITY_YEARS = (
    1000,
    1500,
    1600,
    1700,
    1800,
    1900,
    2000,
    2500,
    5000,
    10000,
)
