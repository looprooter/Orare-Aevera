# COSMOLOGY Validated Range

**Phase 13 — Measured validation summary**  
All numbers sourced from frozen audits; no calibration applied.

Validation reference: **NASA/JPL Horizons DE441** frozen exports (`DATA/horizons/`).

---

## Planetary (VSOP87B heliocentric)

### Validated epochs

**1600–3000 CE** — 12 drift-validation epochs  
Source: `DATA/audits/scientific_validity_statement.json`, `DATA/audits/drift_audit.json`

Epochs include: 1600, 1700, 1800, 1900, 2000, 2012-12-21, 2026-05-31, 2030, 2100, 2200, 2500, 3000.

### J2000 accuracy (near-term core epochs)

Six-epoch campaign (`accuracy_report.json`):

| Body | RMS Δλ (deg) | Max \|Δλ\| (deg) |
|------|--------------|------------------|
| Mercury | — | — |
| Venus | — | — |
| Mars | — | — |

Near-term scorecard (`scorecard.json`, geocentric longitude scores vs Horizons):

| Body | Longitude score |
|------|-----------------|
| Mercury | 94.86 |
| Venus | 89.79 |
| Mars | 98.65 |
| Jupiter | 95.94 |
| Saturn | 95.13 |
| Uranus | 94.99 |
| Neptune | 94.80 |
| **Planetary position (aggregate)** | **99.30** |

### Planetary position accuracy history

Longitudinal drift grid summary (`drift_audit.json` → `summary_by_body`, heliocentric position_error_km RMS):

| Body | RMS Δλ (deg) | Max \|Δλ\| (deg) | RMS position error (km) |
|------|--------------|------------------|-------------------------|
| Mercury | 0.309 | 0.735 @ 3000 | 87.8 |
| Venus | 1.282 | 3.601 @ 2500 | 1,068 |
| Mars | 0.220 | 0.612 @ 2200 | (see audit) |
| Jupiter | 0.158 | 0.341 @ 1800 | 19,010 |
| Saturn | 0.136 | 0.288 @ 1800 | (see audit) |
| Uranus | 0.183 | 0.384 @ 1700 | (see audit) |
| Neptune | 0.169 | 0.347 @ 1700 | 46,955 |

Full per-epoch tables: `DATA/audits/planetary_accuracy_history.json`, `DATA/audits/accuracy_envelope.json`

### Known outer-planet drift behavior

From `drift_audit.json`:

- **Jupiter:** RMS heliocentric position error ~19,010 km; max Δλ 0.341° at epoch 1800; distance error max 0.007 AU at epoch 2200.
- **Neptune:** RMS heliocentric position error ~46,955 km; max \|Δλ\| 0.347° at epoch 1700; max position error ~81,675 km at epoch 2200.
- **Pattern:** VSOP87 truncation error grows at distant epochs; outer planets show largest absolute position errors while remaining within sub-degree longitude for most epochs.

Envelope thresholds: `accuracy_envelope.json` classifies position errors into 100 / 1,000 / 10,000 / 100,000 km bands per epoch.

---

## Lunar (Meeus Chapter 47 — production)

Source: `drift_audit.json`, `lunar_model_recommendation.json`, `accuracy_report.json`

| Metric | Value | Audit |
|--------|-------|-------|
| **RMS Δλ (drift grid, 12 epochs)** | **0.005473°** (~19.7 arcsec) | `drift_audit.json` |
| **Max \|Δλ\|** | **0.014057°** (~50.6 arcsec) @ epoch 1600 | `drift_audit.json` |
| RMS Δλ (6 core epochs) | 0.003574° | `accuracy_report.json` |
| Scorecard longitude score | 99.64 | `scorecard.json` |

### Recommended operating range

**1600–3000 CE** — same drift grid as planetary validation. Meeus remains sub-arcminute RMS across all tested epochs.

For research comparison: ELP2000_FULL RMS Δλ ≈ 83.8° vs Horizons on the same grid (`elp_closure_report.json`) — not production suitable.

---

## Solar (Earth-derived geocentric)

Sources: `accuracy_report.json`, `drift_audit.json`, `solar_phase12_5_summary.json`, `solar_accuracy_report.json`

### J2000 accuracy

| Metric | Value |
|--------|-------|
| Δλ at J2000 | **−0.004606°** (~−16.6 arcsec) |
| 6-epoch RMS Δλ | 0.063° |
| 6-epoch max \|Δλ\| | 0.125° @ epoch 1900 |

### Historical drift behavior (full 1600–3000 grid)

| Metric | Value |
|--------|-------|
| RMS Δλ | 0.554° |
| Max \|Δλ\| | 1.570° @ epoch 3000 |
| Scorecard longitude score | 93.68 |

Historical subset (8 epochs, Phase 12.5): RMS Δλ 0.669°, max 1.570° (`solar_phase12_5_summary.json`).

### Earth-dependency findings

Phase 12.5 decomposition (`solar_phase12_5_summary.json`):

- **~88.2%** of Sun longitude RMS attributed to Earth model
- Earth–Sun longitude correlation **r ≈ 0.9997**
- Primary limit: **(A) Earth model limited**
- Largest single improvement path: improve VSOP87 Earth heliocentric ephemeris

Sun is stored in ECLIPTIC_J2000 with Meeus aberration; Observatory converts to apparent ecliptic of date for Horizons comparison (`solar_frame_audit.json`).

---

## Barycentric (mass-weighted SSB)

Sources: `barycentric_validation_report.json`, `barycentric_stability_report.json`

### J2000 position errors vs Horizons DE441 (CENTER=500@0)

| Body @ SSB | Position error (km) |
|------------|---------------------|
| **Sun** | **116.31** |
| **Earth** | **1,000.71** |

### Validated stability range

**1000–10000 CE** — stability audit epochs: 1000, 1500, 1600, 1700, 1800, 1900, 2000, 2500, 5000, 10000 (`barycentric_stability_report.json`).

SSB offset and velocity remain physically plausible across all tested years; Jupiter dominates mass contribution.

History: `DATA/audits/barycentric_accuracy_history.json`

---

## Consolidated reference

Machine-readable envelopes: `DATA/audits/cosmology_error_envelope.json`

Overall scorecard (`scorecard.json`):

| Domain | Score |
|--------|-------|
| Sun | 93.68 |
| Moon | 99.64 |
| Planetary position | 99.30 |
| Planetary velocity | 97.84 |
| **Overall** | **97.62** |
