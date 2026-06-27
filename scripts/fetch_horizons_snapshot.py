#!/usr/bin/env python3
"""
Fetch geocentric apparent ecliptic Sun/Moon from JPL Horizons and write validation JSON.

Usage:
  poetry run python scripts/fetch_horizons_snapshot.py

Requires network access to ssd.jpl.nasa.gov.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SNAPSHOT_UTC = "2026-05-31 08:45:00"
from DATA.paths import paths

OUTPUT = paths.validation / "blue_moon_2026.json"


def _horizons_query(body_id: str) -> dict:
    params = {
        "format": "json",
        "COMMAND": f"'{body_id}'",
        "EPHEM_TYPE": "OBSERVER",
        "CENTER": "500@399",
        "START_TIME": f"'{SNAPSHOT_UTC} UTC'",
        "STOP_TIME": f"'{SNAPSHOT_UTC} UTC'",
        "STEP_SIZE": "'1 m'",
        "QUANTITIES": "'31,20'",
        "REF_PLANE": "ECLIPTIC",
        "APPARENT": "AIRLESS",
        "CAL_FORMAT": "CAL",
        "TIME_DIGITS": "MINUTES",
        "ANG_FORMAT": "DEG",
        "CSV_FORMAT": "NO",
        "OBJ_DATA": "YES",
    }
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as resp:
        return json.loads(resp.read().decode())


def _parse_result(data: dict) -> tuple[float, float, float]:
    block = data["result"]
    lines = block.split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip().startswith("$$SOE"))
    end = next(i for i, line in enumerate(lines) if line.strip().startswith("$$EOE"))
    row = lines[start + 1].strip()
    parts = [p.strip() for p in row.split(",")]
    lon = float(parts[2])
    lat = float(parts[3])
    dist = float(parts[4])
    return lon, lat, dist


def main() -> None:
    sun_lon, sun_lat, sun_dist = _parse_result(_horizons_query("10"))
    moon_lon, moon_lat, moon_dist = _parse_result(_horizons_query("301"))

    sep = moon_lon - sun_lon
    if sep < 0:
        sep += 360.0
    if sep > 180:
        sep = 360.0 - sep
    # Full moon: elongation should be near 180
    elongation = moon_lon - sun_lon
    if elongation < 0:
        elongation += 360.0

    payload = {
        "id": "blue_moon_2026",
        "label": "Blue Moon Validation Event",
        "utc_iso": datetime(2026, 5, 31, 8, 45, 0, tzinfo=timezone.utc).isoformat(),
        "description": (
            "Full Moon (Blue Moon / micromoon). External reference from NASA/JPL Horizons DE441. "
            "Used to verify Aevaran Engine output — never used to calibrate orbital constants."
        ),
        "sources": [
            {
                "name": "NASA/JPL Horizons On-Line Ephemeris System",
                "ephemeris": "DE441",
                "url": "https://ssd.jpl.nasa.gov/horizons/",
                "api": "https://ssd.jpl.nasa.gov/api/horizons.api",
                "quantities": "31 (observer ecliptic lon/lat), 20 (range AU)",
                "reference_plane": "ECLIPTIC (ecliptic-of-date, apparent)",
                "center": "geocentric (500@399)",
                "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            },
            {
                "name": "AstroPixels — Fred Espenak",
                "url": "http://astropixels.com/ephemeris/moon/moon2026.html",
                "notes": "Lists FULL moon 2026-05-31 at 08:46 UTC",
            },
            {
                "name": "EarthSky",
                "url": "https://earthsky.org/astronomy-essentials/when-is-the-next-blue-moon/",
                "notes": "Full Moon peak 08:45 UTC on 2026-05-31",
            },
        ],
        "phase_constraint": {
            "moon_sun_separation_deg": 180.0,
            "definition": (
                "At Full Moon, geocentric apparent ecliptic longitude of Moon minus Sun equals 180 degrees."
            ),
            "tolerance_deg": 1.0,
        },
        "bodies": {
            "sun": {
                "ecliptic_longitude_deg": sun_lon,
                "ecliptic_latitude_deg": sun_lat,
                "distance_au": sun_dist,
            },
            "moon": {
                "ecliptic_longitude_deg": moon_lon,
                "ecliptic_latitude_deg": moon_lat,
                "distance_au": moon_dist,
            },
        },
        "derived_from_external": {
            "moon_sun_separation_deg": elongation,
            "phase_name": "Full Moon",
            "note": "Separation computed from JPL Horizons Sun/Moon ecliptic longitudes at snapshot UTC.",
        },
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")

    print(f"Wrote {OUTPUT}")
    print(f"Sun λ={sun_lon:.7f}°  Moon λ={moon_lon:.7f}°  Moon−Sun={elongation:.7f}°")


if __name__ == "__main__":
    main()
