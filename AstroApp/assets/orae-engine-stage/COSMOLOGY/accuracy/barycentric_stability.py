"""Phase 11 barycentric stability audit across millennial years."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.astronomy.solar_system_barycenter import (
    barycenter_finite,
    compute_ssb_at_time,
    sun_barycentric_state,
)
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.reference.drift_epochs import BARYCENTRIC_STABILITY_YEARS
from COSMOLOGY.stability.report import _t_atomic_for_year

from DATA.paths import paths


def build_barycentric_stability_report(engine: CosmicEngine | None = None) -> dict[str, Any]:
    eng = engine or CosmicEngine(VSOP87Backend())
    years_data: dict[str, Any] = {}
    issues_all: list[str] = []
    prev_sun_dist: float | None = None

    for year in BARYCENTRIC_STABILITY_YEARS:
        t = _t_atomic_for_year(year)
        year_issues: list[str] = []
        try:
            ssb = compute_ssb_at_time(eng, t)
            sun = sun_barycentric_state(ssb)
            if not barycenter_finite(ssb):
                year_issues.append("non-finite SSB values")
            if sun.distance_from_ssb_km is None or not math.isfinite(sun.distance_from_ssb_km):
                year_issues.append("non-finite sun_ssb_distance")
            if sun.distance_from_ssb_km and sun.distance_from_ssb_km > 0.02 * KM_PER_AU:
                year_issues.append(f"sun_ssb_distance exceeds 0.02 AU ({sun.distance_from_ssb_km:.0f} km)")
            vel_mag = ssb.barycenter_velocity_au_per_day.magnitude()
            if not math.isfinite(vel_mag):
                year_issues.append("non-finite ssb velocity")
            if prev_sun_dist is not None and sun.distance_from_ssb_km:
                jump = abs(sun.distance_from_ssb_km - prev_sun_dist)
                if jump > 500_000:
                    year_issues.append(f"large year-to-year sun_ssb jump: {jump:.0f} km")
            prev_sun_dist = sun.distance_from_ssb_km

            dominant = max(
                ssb.planetary_mass_contributions_pct.items(),
                key=lambda kv: kv[1],
            )[0]

            years_data[str(year)] = {
                "utc_iso": f"{year}-01-01T12:00:00+00:00",
                "t_atomic": t,
                "sun_ssb_distance_km": sun.distance_from_ssb_km,
                "sun_ssb_distance_au": sun.distance_from_ssb_au,
                "ssb_velocity_au_per_day": vel_mag,
                "ssb_offset_au": ssb.barycenter_position_au.as_dict(),
                "dominant_mass_contributor": dominant,
                "planetary_mass_contributions_pct": ssb.planetary_mass_contributions_pct,
                "total_mass_ratio": ssb.total_mass_ratio,
                "finite": len(year_issues) == 0,
                "issues": year_issues,
            }
            issues_all.extend(year_issues)
        except Exception as exc:
            years_data[str(year)] = {
                "finite": False,
                "issues": [f"compute failed: {exc}"],
            }
            issues_all.append(f"year {year}: {exc}")

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase11",
        "years_tested": list(BARYCENTRIC_STABILITY_YEARS),
        "epochs": years_data,
        "overall_finite": len(issues_all) == 0,
        "issues": issues_all,
    }


def write_barycentric_stability_report(engine: CosmicEngine | None = None) -> Path:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out = paths.audits / "barycentric_stability_report.json"
    out.write_text(
        json.dumps(build_barycentric_stability_report(engine), indent=2) + "\n",
        encoding="utf-8",
    )
    return out
