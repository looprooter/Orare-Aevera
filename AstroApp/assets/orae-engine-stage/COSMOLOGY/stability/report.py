"""Structural stability audit across millennial simulation dates."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.constants import JD_EPOCH, SECONDS_PER_DAY

from DATA.paths import paths as data_paths
_TEST_YEARS = (1000, 1500, 2000, 2500, 5000, 10000)


def _jd_gregorian_noon(year: int) -> float:
    """JD at 12:00 UTC on Jan 1 (proleptic Gregorian), any integer year."""
    y, m, d = year, 1, 1
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5 + 0.5


def _t_atomic_for_year(year: int) -> float:
    if 1 <= year <= 9999:
        utc = datetime(year, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        return mayan_seconds_since_epoch(utc)
    return (_jd_gregorian_noon(year) - JD_EPOCH) * SECONDS_PER_DAY


def _check_body(name: str, lon: float, lat: float, dist: float, ra: float, dec: float) -> list[str]:
    issues: list[str] = []
    for label, val in (
        ("longitude", lon),
        ("latitude", lat),
        ("distance", dist),
        ("ra", ra),
        ("dec", dec),
    ):
        if not math.isfinite(val):
            issues.append(f"{name}: {label} not finite ({val})")
    if abs(lat) > 90.0:
        issues.append(f"{name}: |latitude| > 90° ({lat})")
    if dist <= 0 or dist > 100.0:
        issues.append(f"{name}: distance out of range ({dist} AU)")
    return issues


def run_stability_audit(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    results: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Structural stability — no NaNs, no exploding coordinates",
        "years_tested": list(_TEST_YEARS),
        "epochs": {},
        "overall_stable": True,
    }

    for year in _TEST_YEARS:
        t = _t_atomic_for_year(year)
        utc_label = f"{year}-01-01T12:00:00+00:00"
        epoch_issues: list[str] = []
        try:
            if year >= 10000:
                # datetime.utc conversion overflows; test ephemeris core only
                sun = eng.backend.sun_position(t)
                moon = eng.backend.moon_position(t)
                bodies = [("sun", sun), ("moon", moon)]
                epoch_issues.append(
                    "note: year>=10000 uses backend-only path (UTC display not materialized)"
                )
            else:
                state = eng.compute_state(t)
                bodies = [
                    ("sun", state.sun),
                    ("moon", state.moon),
                    ("earth", state.earth),
                ] + [(n, p) for n, p in state.planets.items()]
                jd_ok = math.isfinite(state.julian_date) and state.julian_date > 0
                if not jd_ok:
                    epoch_issues.append(f"invalid julian_date {state.julian_date}")
            for name, body in bodies:
                epoch_issues.extend(
                    _check_body(
                        name,
                        body.ecliptic_longitude_deg,
                        body.ecliptic_latitude_deg,
                        body.distance_au,
                        body.ra_deg,
                        body.dec_deg,
                    )
                )
        except Exception as exc:
            epoch_issues.append(f"compute_state failed: {exc}")

        hard_issues = [i for i in epoch_issues if not i.startswith("note:")]
        stable = len(hard_issues) == 0
        results["epochs"][str(year)] = {
            "utc_iso": utc_label,
            "t_atomic": t,
            "stable": stable,
            "issues": epoch_issues,
        }
        if not stable:
            results["overall_stable"] = False

    return results


def write_stability_report(engine: CosmicEngine | None = None) -> Path:
    payload = run_stability_audit(engine)
    data_paths.stability.mkdir(parents=True, exist_ok=True)
    path = data_paths.stability / "stability_report.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path
