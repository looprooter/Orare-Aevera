"""Planetary mass registry for solar-system barycenter (Phase 10).

Mass ratios M/M_sun from JPL planetary ephemeris documentation (DE441 family).
Earth entry is the Earth–Moon system (EMB) mass used in heliocentric SSB estimates.
"""

from __future__ import annotations

# M / M_sun — JPL approximate (DE441 / Horizons family)
PLANETARY_MASS_RATIO: dict[str, float] = {
    "mercury": 1.6601215237e-7,
    "venus": 2.4478383116e-6,
    "earth": 3.0034859207e-6,  # Earth–Moon system (EMB)
    "mars": 3.2266134677e-7,
    "jupiter": 9.5479063476e-4,
    "saturn": 2.8587830734e-4,
    "uranus": 4.3663757441e-5,
    "neptune": 5.1513933969e-5,
}

MASS_PROVENANCE = (
    "JPL planetary ephemeris mass ratios (M/M_sun); "
    "Earth–Moon combined mass for VSOP87 heliocentric Earth position"
)

# km³/s² — IAU 2015 nominal GM☉; body GM = GM☉ × (M/M_sun)
GM_SUN_KM3_S2: float = 1.32712440018e11

PLANETARY_GM_KM3_S2: dict[str, float] = {
    name: GM_SUN_KM3_S2 * ratio for name, ratio in PLANETARY_MASS_RATIO.items()
}

# Alias for dynamical modules
PLANETARY_MASSES = PLANETARY_MASS_RATIO
PLANETARY_GM = PLANETARY_GM_KM3_S2

BARYCENTER_BODIES: tuple[str, ...] = tuple(PLANETARY_MASS_RATIO.keys())

TOTAL_PLANETARY_MASS_RATIO: float = sum(PLANETARY_MASS_RATIO.values())
