# COSMOLOGY — Scientific model catalog

Implementation code remains in `ephemeris/`, `astronomy/`, and `orientation/`. This directory documents **which models exist**, where they live, and provenance.

See `registry.json` for machine-readable metadata. Subfolders hold per-model notes.

| Model | Code location | Role |
|-------|---------------|------|
| VSOP87B | `ephemeris/planet_pipeline.py`, `vsop87_data.py`, `vsop87_planet_rb_data.py` | Heliocentric L/B/R planets + Earth |
| Meeus Ch. 47 | `astronomy/meeus_ch47.py`, `lunar.py` | Enhanced geocentric Moon |
| IAU 2000B | `orientation/iau2000b.py` | Nutation |
| IAU 2006 | `orientation/precession.py` | Precession |
| Finite-difference velocity | `ephemeris/planet_velocity.py` | Planetary v (AU/day), Δt=60s |

Coefficients and Horizons provenance: `DATA/reference/`.
