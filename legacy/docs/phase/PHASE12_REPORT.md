# Phase 12 Report — ELP2000 + EMB Foundation

## Mission

Phase 12 adds a **parallel** Earth–Moon scientific layer alongside production Meeus lunar ephemeris:

- Earth–Moon Barycenter (EMB) kinematics
- Full ELP2000-82B lunar backend (`ELP2000_FULL`)
- Comparative validation vs Horizons DE441
- Production decision framework (`recommended_lunar_model()`)

**No changes** to `compute_state()`, VSOP87B planetary pipeline, SSB mass model, `CALENDAR/`, `DIVINATION/`, or `AstroApp/`.

## Architecture (preserved)

| Component | Phase 12 action |
|-----------|-----------------|
| `CosmicEngine.compute_state()` | Unchanged — Moon via `VSOP87Backend` → Meeus Ch. 47 |
| VSOP87B planets | Untouched |
| Phase 10 SSB | Untouched; EMB Earth position available for additive analysis |
| Horizons | Validation-only |

### Additive APIs

- `CosmicEngine.compute_emb_state(t)`
- `CosmicEngine.compute_earth_reference_states(t)` → `EarthReferenceStates` (geocenter + emb)
- `ELP2000Backend.compute_moon_state(t)` — parallel lunar path only

## Deliverables

| Artifact | Path |
|----------|------|
| EMB module | `COSMOLOGY/astronomy/earth_moon_barycenter.py` |
| ELP2000 evaluator | `COSMOLOGY/ephemeris/elp2000_full.py`, `elp2000_series.py` |
| IMCCE coefficients | `DATA/reference/elp82b/ELP1–ELP36` |
| Lunar registry | `COSMOLOGY/models/lunar/` |
| Lunar comparison | `COSMOLOGY/observatory/lunar_comparison.py` |
| EMB validation | `COSMOLOGY/observatory/emb_validation.py` |
| Audits | `DATA/audits/lunar_comparison_report.json`, `emb_validation_report.json`, `lunar_accuracy_history.json`, `phase12_scientific_audit.json` |

## Validation results (drift epochs, Horizons DE441)

### Meeus Ch. 47 (production)

| Metric | Phase 11 | Phase 12 measured |
|--------|----------|-------------------|
| RMS Δλ | 0.0055° | **0.00547°** |
| Max Δλ | 0.014° | **0.01406°** |

Meeus remains within Phase 11 baseline across all 12 drift-validation epochs.

### ELP2000-82B full (`ELP2000_FULL`)

| Metric | Target | Phase 12 measured |
|--------|--------|-------------------|
| RMS Δλ | < 0.003° | **83.79°** (evaluator not yet Fortran-parity) |
| Max Δλ | < 0.008° | **166.33°** |

Near J2000, ELP longitude error is ~1.8°; errors grow at historical epochs (1600–1800), indicating the Python series evaluator requires parity verification against IMCCE `elp82b_2.f` (not bundled on current FTP).

**No calibration or coefficient fitting was applied.**

### EMB

- Engine EMB offset from geocenter: **~1.9–4.7 Mm** depending on epoch (mass-weighted μ/(1+μ) formula).
- SSB shift using EMB Earth vs geocenter: **~0.006 km** (sub-km at sampled epochs).
- Horizons EMB vector references sparse in drift archive — geocenter-vs-EMB Horizons gaps not fully populated.

## Production decision

`recommended_lunar_model()` → **`MEEUS_CH47`**

ELP2000_FULL is **not** promoted. Criteria require measured RMS improvement and targets (< 0.003° RMS, < 0.008° max) without calibration.

## Known follow-up (Phase 12.1)

1. Fortran parity test vs IMCCE `elp82b_2` reference implementation
2. Frame pipeline: ELP dynamical ecliptic → mean equinox of date harmonization
3. Populate Horizons EMB vectors for full `emb_validation_report` gaps
4. Optional SSB production path using EMB Earth mass centroid (additive only)

## Tests

93 tests passing (85 prior + 8 Phase 12). Run audits:

```bash
python scripts/generate_phase12_audit.py
pytest tests/test_phase12_lunar_emb.py -q
```
