# Phase 12.5 Report — Solar Accuracy Decomposition Audit

## Mission

Measurement-only scientific audit of Oracle Sun vs JPL Horizons DE441. No production changes, fitting, or calibration.

## Executive finding

**Primary limit: (A) Earth model limited**

Sun geocentric error is **strongly inherited from VSOP87 Earth heliocentric error** (Pearson r ≈ **0.9997**). ~**88%** of decomposed stage-increment magnitude is attributable to Earth orbital error; aberration, precession, and nutation each contribute ~**3–5%** on average.

Near J2000, production Sun error is **sub-arcminute** (~−0.005°). Large campaign RMS on the full 1600–3000 grid (~**0.55°**) is driven by **distant-epoch VSOP87 Earth drift** (worst: epoch 3000, |Δλ| ≈ **1.57°**, Earth vector error ≈ **7,045,000 km**).

## Measured baseline

| Metric | Full drift grid (12 epochs) | Historical subset (8 epochs) | Moon (reference) |
|--------|----------------------------|------------------------------|------------------|
| RMS Δλ | **0.554°** | **0.669°** | **0.0055°** |
| Max \|Δλ\| | **1.570°** (3000) | same | ~0.014° |

User near-term baseline (~0.06° RMS) applies to core validation epochs (J2000, Oracle Epoch, 1900, 2030); distant centuries dominate the drift grid.

### Historical epochs (user-specified)

| Year | Δλ (deg) |
|------|----------|
| 1600 | −0.526 |
| 1700 | −0.376 |
| 1800 | −0.277 |
| 1900 | +0.061 |
| 2000 (J2000) | −0.005 |
| 2030 | +0.061 |
| 2500 | +0.066 |
| 3000 | +1.570 |

## Priority 1 — Error decomposition (`solar_error_decomposition.json`)

Estimated percentage breakdown (stage-increment attribution):

| Category | Share |
|----------|-------|
| Earth model | **~88%** |
| Aberration | ~5% |
| Precession | ~3% |
| Nutation | ~3% |

Mean incremental contributions (deg):

| Correction | Mean contribution |
|------------|-------------------|
| Aberration | +0.0042 |
| Precession | +0.0016 |
| Nutation | −0.0016 |

**Key test:** With Horizons Earth vector (perfect Earth), aberration pipeline residual mean ≈ **−0.084°** vs production **+0.134°** mean — Earth dominates.

## Priority 2 — Earth dependency (`solar_earth_dependency.json`)

- **Correlation** Earth heliocentric λ error vs Sun production λ error: **0.9997**
- **Improving Earth alone would help:** YES
- Sun error tracks Earth antipodal geometry (geocentric Sun = −Earth)

## Priority 3 — Apparent pipeline (`solar_apparent_pipeline.json`)

Cumulative lineage (audit replica of production):

```
VSOP87 Earth heliocentric
    ↓ negate
Geometric geocentric Sun (J2000)
    ↓ light-time (distance)
    ↓ Meeus annual aberration (longitude)
    ↓ IAU 2006 precession → mean ecliptic of date
    ↓ IAU 2000B nutation → apparent ecliptic
    ↓ Production harmonization (J2000+aberration + Observatory precession/nutation)
Horizons DE441 compare
```

At J2000, geometric vs aberration vs production harmonized errors are all **~0.005°** — corrections are negligible near epoch; Earth geometry dominates at distance.

## Priority 4 — Frame audit (`solar_frame_audit.json`)

| Layer | Frame |
|-------|-------|
| Oracle `BodyPosition.frame` | **ECLIPTIC_J2000** |
| Aberration | Applied in backend (longitude) |
| Precession + nutation | Applied at **Observatory compare** time |
| Horizons reference | **ECLIPTIC_OF_DATE** (AIRLESS apparent) |

Sun is **not** stored as apparent ecliptic of date internally; harmonization bridges J2000+aberration → Horizons frame at validation.

## Success criteria answers

### Q1 — Error percentage breakdown

~**88%** Earth model, ~**5%** aberration, ~**3%** precession, ~**3%** nutation (frame harmonization residual ≈ 0 at production path).

### Q2 — Largest gain for RMS < 0.03°

**Improve VSOP87 Earth heliocentric ephemeris** (or import DE441 Earth) — single largest measured lever.

### Q3 — Primary limit

**(A) Earth model limited** — supported by r ≈ 0.9997 and 88% decomposition.

Not primarily (B) aberration, (C) frame mismatch at J2000, or (D) near practical limit globally — though near J2000 Sun is already within ~0.005°.

## Architectural compliance

- `compute_state()`, `CosmicEngine`, `VSOP87Backend`, Meeus lunar, barycentric — **unchanged**
- No coefficient fitting or Horizons calibration
- Audit-only modules under `COSMOLOGY/observatory/` and `COSMOLOGY/accuracy/`

## Artifacts

| File | Purpose |
|------|---------|
| `solar_accuracy_report.json` | Historical + full-grid statistics |
| `solar_error_decomposition.json` | Category breakdown |
| `solar_earth_dependency.json` | Earth–Sun correlation |
| `solar_frame_audit.json` | Frame determination |
| `solar_apparent_pipeline.json` | Stage ladder |
| `solar_accuracy_history.json` | Append-only history |
| `solar_phase12_5_summary.json` | Machine-readable Q&A |

Generator: `scripts/generate_phase12_5_audit.py`
