# Oracle Astronomy Engine — Phase 5 Report

Validation, canonical state vectors, frame harmonization, and audit infrastructure.

## 1. Accuracy at Blue Moon (`blue_moon_2026`)

| Body | Raw Δλ vs JPL | Harmonized Δλ | Frame conversion |
|------|---------------|---------------|------------------|
| Moon | ~−0.0009° (~3 arcsec) | same | Engine `MEAN_ECLIPTIC_OF_DATE` vs JPL apparent |
| Sun | ~−0.27° | **~+0.073°** | `ECLIPTIC_J2000` → precession + nutation |

Harmonized Sun error is within ~4 arcmin of JPL without recalibrating VSOP87. Residual is consistent with VSOP truncation and aberration applied in J2000 vs JPL apparent-of-date.

## 2. J2000 state vector provenance

| Item | Value |
|------|--------|
| File | `COSMOLOGY/reference/j2000_state_vectors.json` |
| Source | NASA/JPL Horizons DE441 `EPHEM_TYPE=VECTORS` |
| Epoch target | JD 2451545.0 TDB (`2000-01-01 12:00`) |
| Frame | J2000 ecliptic, AU / AU·day⁻¹ |
| Bodies | Sun (SSB), Moon, Mercury–Pluto (heliocentric) |
| Origins | `SOLAR_SYSTEM_BARYCENTER` (Sun), `SUN` (others) |
| Generator | `poetry run python scripts/fetch_reference_data.py --j2000` |
| Provenance block | `provenance.query_parameters`, `extraction_date_utc` |

Parser fix: Horizons requires `START_TIME < STOP_TIME`; VEC_TABLE=2 uses separate position/velocity lines.

## 3. Frame audit

| Component | Frame |
|-----------|--------|
| VSOP87 Sun/planets | `ECLIPTIC_J2000` + aberration + light-time |
| Meeus Moon | `MEAN_ECLIPTIC_OF_DATE` |
| JPL Observatory JSON | `ECLIPTIC_OF_DATE` (apparent, AIRLESS) |
| Harmonization | `COSMOLOGY/astronomy/frame_transform.py` |
| Observatory crosscheck | `engine_frame`, `external_frame`, `conversion_applied`, `delta_*` |

Supported explicit conversions: ICRF≈J2000, J2000 ↔ mean/true ecliptic of date (IAU 2006 + IAU 2000B).

## 4. Blue Moon timestamp provenance

| Class | UTC | Notes |
|-------|-----|--------|
| Almanac (minute) | 08:45 | EarthSky, timeanddate — no seconds |
| Interpolated legacy | 08:45:12.463 | Linear fit between 1-minute Horizons samples |
| **Direct Horizons** | **2026-May-31 08:45:12** | Integer-second OBSERVER query (fractional .463 not accepted by API) |
| Syzygy (1 s grid) | 08:45:00 | Elongation 179.9984226° |

Files: `observatory/external_data/blue_moon_2026.json`, `blue_moon_timestamp_provenance.json`.

## 5. Validation history

`COSMOLOGY/reference/validation_history/`:

- `phase3_blue_moon.json` — Moon ~−78°, Sun ~−0.27°
- `phase4_blue_moon.json` — Moon ~−0.0026°, Sun ~−0.27°
- `phase5_blue_moon.json` — Moon ~−0.0009°, Sun harmonized ~+0.073°

## 6. Barycentric integration (diagnostics only)

| Item | Status |
|------|--------|
| Module | `COSMOLOGY/astronomy/barycenter.py` |
| SSB offset | Mass-weighted major planets (infrastructure) |
| Origins | `SUN`, `EARTH`, `SOLAR_SYSTEM_BARYCENTER` helpers |
| Exposure | `barycenter_diagnostics` in Observatory snapshot reports |
| Engine | **Not** integrated into VSOP87 propagation |

## 7. Planetary external snapshots

`observatory/external_data/horizons_*.json` for:

- `j2000`, `oracle_epoch`, `winter_solstice_2012`, `blue_moon_2026`

Geocentric apparent ecliptic (Earth omitted at geocenter). Observatory compares per-body `delta_lambda`, `delta_beta`, `delta_distance`, `delta_ra`, `delta_dec` when references exist.

## Architecture (unchanged)

- **Core Engine** — authoritative; no observatory imports
- **Observatory** — measurement only; frame harmonization does not alter engine state
- **Diagnostics** — explanation only

## Tests

```bash
poetry run python -m pytest tests -q
```
