# Oracle COSMOLOGY — Phase 7 Report

## Objective

Complete planetary state vectors (L, B, R, Cartesian position, velocity), expand validation against NASA/JPL Horizons, and strengthen provenance — without calibrating the engine to validation data.

## Priority 1 — Planetary audit

`COSMOLOGY/accuracy/planetary_audit.py` writes `COSMOLOGY/accuracy/planetary_audit.json` documenting pre-Phase-7 placeholders (B=0, R=1 AU, no velocity) and post-Phase-7 VSOP87B L/B/R + finite-difference velocity.

## Priority 2 — VSOP87 radius (and latitude)

- Coefficients parsed from **VSOP87B** (IMCCE) via `scripts/parse_vsop87d_imcce.py`.
- Truncated B0–B1 and R0–R1 per planet in `COSMOLOGY/ephemeris/vsop87_planet_rb_data.py`.
- `COSMOLOGY/ephemeris/vsop87.py`: `_eval_series_physical` for B (rad) and R (AU); longitude still uses 1e-8 scale.

## Priority 3 — Cartesian position

Heliocentric `position_au` (x, y, z) in AU from spherical L, B, R; frame `ECLIPTIC_J2000`, center `HELIOCENTRIC`.

## Priority 4 — Velocity

`COSMOLOGY/ephemeris/planet_velocity.py`: central difference with **Δt = 60 s**, output **AU/day**. Sun uses `_sun_geocentric_body` (no recursion) for differencing.

## Priority 5 — Vector validation

`COSMOLOGY/observatory/vector_validation.py` → `observatory/vector_validation_report.json` with `position_error_km` and `velocity_error_km_per_s` per body/epoch vs `observatory/external_data/horizons_vectors/{epoch}.json`.

Fetch: `python scripts/fetch_reference_data.py --horizons-vectors`

## Priority 6 — Reference epochs

Added **1900-01-01** and **2030-01-01** to snapshot and Horizons fetch epochs in `scripts/fetch_reference_data.py`.

## Priority 7 — J2000 archive

`reference/j2000_state_vectors.json` regenerated with Horizons VECTORS; `verify_j2000` adds checksum and validation metadata.

## Priority 8 — Validation manifest

`COSMOLOGY/reference/validation_manifest.py` → `reference/validation_manifest.json` (checksum + provenance per external file, including `horizons_vectors/*.json`).

## Priority 9 — Scorecard 2.0

`observatory/scorecard.json` fields: `sun_accuracy`, `moon_accuracy`, `planetary_position_accuracy`, `planetary_velocity_accuracy`, `overall_accuracy` (legacy `*_score` aliases retained).

## Regenerate artifacts

```bash
python scripts/fetch_reference_data.py --planetary-snapshots
python scripts/fetch_reference_data.py --horizons-vectors
python scripts/fetch_reference_data.py --validation-manifest
python scripts/generate_phase7_audit.py
```

## Architectural compliance

- Core engine authoritative; Observatory measures only.
- No fitting or tuning to Horizons.
