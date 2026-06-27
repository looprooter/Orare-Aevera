# Oracle COSMOLOGY — Phase 7.1 Report

## Goal

Enforce one canonical planetary state pipeline (consistency refactor, not a physics upgrade).

## Canonical pipeline

```
VSOP87B (L, B, R)
  → Cartesian heliocentric (x, y, z) [AU]
  → Velocity (central FD, Δt = 60 s) [AU/day]
  → ECLIPTIC_J2000 metadata
  → PlanetState / BodyPosition
```

**Module:** `COSMOLOGY/ephemeris/planet_pipeline.py`  
**Entry:** `CosmicEngine.compute_planet_state(body, t)`  
**Source tag:** `VSOP87B_FULL`

## Removed from production flow

- `KeplerFallbackBackend` planetary methods (`planet_position`, `earth_heliocentric`, `compute_planet_state`) raise at runtime.
- Duplicate L-only / split Earth vs planet paths in `vsop87.py` (logic consolidated in `planet_pipeline`).

## Observatory scoring (7.1)

- Geocentric Horizons comparisons use `geocentric_planet_apparent()` (vector difference from unified heliocentric states — not a second ephemeris).
- Scorecard planetary position blends heliocentric vector RMS and geocentric λ/ρ metrics; avoids treating center mismatch as “0% accuracy.”

## Tests

`tests/test_planet_pipeline_unification.py` — 8 strict checks (single LBR entry, no R=1 placeholder, Kepler blocked, engine delegation).

## Regenerate

```bash
python scripts/generate_phase7_audit.py
pytest tests/test_planet_pipeline_unification.py -q
```
