"""Human-readable barycentric diagnostics (Phase 10)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from COSMOLOGY.astronomy.solar_system_barycenter import (
    compute_ssb_at_time,
    ssb_diagnostics_dict,
    sun_barycentric_state,
)

if TYPE_CHECKING:
    from COSMOLOGY.core.engine import CosmicEngine


def format_barycentric_report(engine: CosmicEngine, t: float) -> str:
    """Plain-text SSB summary for diagnostics and documentation."""
    ssb = compute_ssb_at_time(engine, t)
    diag = ssb_diagnostics_dict(ssb)
    sun = sun_barycentric_state(ssb)
    lines = [
        "Solar System Barycenter (SSB) — Phase 10 diagnostics",
        f"Frame: {ssb.frame.value}",
        f"Source: {ssb.source}",
        "",
        "SSB offset from Sun (heliocentric AU):",
        f"  x = {ssb.barycenter_position_au.x:+.9f}",
        f"  y = {ssb.barycenter_position_au.y:+.9f}",
        f"  z = {ssb.barycenter_position_au.z:+.9f}",
        f"  |r| = {ssb.distance_from_sun_au:.9f} AU ({ssb.distance_from_sun_km:,.1f} km)",
        "",
        "Sun relative to SSB:",
        f"  x = {sun.position_au.x:+.9f} AU",
        f"  y = {sun.position_au.y:+.9f} AU",
        f"  z = {sun.position_au.z:+.9f} AU",
        f"  distance from SSB = {sun.distance_from_ssb_km:,.1f} km",
        "",
        "Mass-weighted contributions (% of SSB sum):",
    ]
    for name, pct in sorted(
        diag["body_mass_contributions_pct"].items(),
        key=lambda kv: kv[1],
        reverse=True,
    ):
        lines.append(f"  {name.capitalize():8s}: {pct:6.2f}%")
    lines.extend(
        [
            "",
            f"Dominant contributor: {diag['dominant_contributor']}",
            f"Total planetary mass ratio Σ(m/M☉): {ssb.total_mass_ratio:.12f}",
        ]
    )
    return "\n".join(lines)


def barycentric_report_dict(engine: CosmicEngine, t: float) -> dict[str, Any]:
    ssb = compute_ssb_at_time(engine, t)
    return {
        "t_atomic": t,
        "report_text": format_barycentric_report(engine, t),
        **ssb_diagnostics_dict(ssb),
    }
