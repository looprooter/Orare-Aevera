# COSMOLOGY Scientific Status

**Phase 13 — Scientific closure and certification**  
**Generated:** 2026-06-01  
**Status:** `SCIENTIFICALLY_MATURE` — ready for CALENDAR development

This document is the permanent scientific baseline for **Cosmology_v1** (COSMOLOGY package). All claims are backed by frozen audits in `DATA/audits/`.

---

## Development cycle summary

**Cosmology_v1** completed the following measured development phases:

| Phase | Focus | Outcome |
|-------|-------|---------|
| 9 | Planetary fidelity | Single canonical VSOP87B pipeline |
| 10 | Barycentric foundation | Mass-weighted SSB production path |
| 11 | Long-term validation | 1600–3000 CE drift grid vs DE441 |
| 12 | Lunar investigation | Meeus vs ELP parallel backends |
| 12.1–12.3 | ELP closure | ELP IMCCE-validated; Meeus retained |
| 12.5 | Solar decomposition | Sun error dominated by Earth model |
| **13** | **Certification** | **Documentation and audit freeze** |

Machine-readable closure: `DATA/audits/cosmology_closure_report.json`

---

## Current production models

### Planetary — VSOP87B (expanded IMCCE coefficients)

- **Implementation:** `COSMOLOGY.ephemeris.planet_pipeline`, `COSMOLOGY.ephemeris.vsop87`
- **Frame:** ECLIPTIC_J2000 heliocentric L, B, R
- **Coefficient source:** IMCCE VSOP87B via `scripts/parse_vsop87d_imcce.py`
- **Registry:** `COSMOLOGY/models/registry.json` (`id: vsop87b`)

### Earth — legacy Earth production path

- **Implementation:** VSOP87B heliocentric Earth state (same pipeline as other planets)
- **Production reference:** Geocenter (not Earth–Moon barycenter as default in `compute_state()`)
- **Additive utilities:** `compute_emb_state()`, `compute_earth_reference_states()` (Phase 12, not default)

### Moon — Meeus Chapter 47

- **Implementation:** `COSMOLOGY.astronomy.meeus_ch47`, invoked via `VSOP87Backend.moon_position`
- **Frame:** ECLIPTIC_J2000 geocentric
- **Recommendation audit:** `DATA/audits/lunar_model_recommendation.json`

### Barycentric — mass-weighted Solar System Barycenter

- **Implementation:** `CosmicEngine.compute_ssb()` (Phase 10)
- **Method:** Mass-weighted sum of heliocentric planetary states
- **Validation:** `DATA/audits/barycentric_validation_report.json`

### Sun — derived from Earth heliocentric state

- **Implementation:** Geocentric negated Earth + light-time correction + Meeus aberration on longitude
- **Stored frame:** ECLIPTIC_J2000 (Observatory applies precession/nutation at validation)
- **Decomposition audit:** `DATA/audits/solar_phase12_5_summary.json`

### Validation — frozen Horizons DE441

- **Role:** Comparison reference only — no calibration applied
- **Drift grid:** `DATA/horizons/drift_validation/`
- **Validity statement:** `DATA/audits/scientific_validity_statement.json`

---

## Recommended production configuration

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| `recommended_planetary_model` | **VSOP87B** | Single canonical pipeline (Phase 7.1/9); ~99.3% position score near-term vs Horizons (`scorecard.json`); validated 1600–3000 CE (`drift_audit.json`) |
| `recommended_lunar_model` | **MEEUS_CH47** | RMS Δλ ≈ 0.0055° vs Horizons on drift grid; ELP2000_FULL does not beat Meeus for Horizons competitiveness (`lunar_model_recommendation.json`, `elp_closure_report.json`) |
| `recommended_barycentric_model` | **MASS_WEIGHTED_SSB** | Phase 10 production path; Sun@SSB ~116 km at J2000; stable 1000–10000 CE (`barycentric_validation_report.json`, `barycentric_stability_report.json`) |
| `recommended_solar_model` | **EARTH_DERIVED_GEOCENTRIC** | Existing architecture; ~88% of Sun longitude error traces to Earth model (`solar_phase12_5_summary.json`); J2000 Δλ ≈ −0.005° (`accuracy_report.json`) |
| `recommended_earth_model` | **VSOP87B_HELIOCENTRIC** | Same VSOP87B pipeline; geocenter default; EMB path available but not promoted |

These recommendations are **frozen defaults** for CALENDAR development. Future accuracy work is optional upgrade, not required foundation work.

---

## Architecture certification

Cosmology_v1 enforces strict layer separation (Phase 8):

| Layer | Role | Modifies engine math? |
|-------|------|----------------------|
| **COSMOLOGY** | Computes physical celestial state | Yes (source of truth) |
| **CALENDAR** | Computes symbolic time structures | No |
| **DIVINATION** | Computes meaning | No |
| **AstroApp** | Displays results | No |
| **DATA** | Stores frozen artifacts and coefficients | No |

**Certified properties:**

- COSMOLOGY computes physical reality only — no calendar or interpretation logic in the engine.
- Observatory (`COSMOLOGY.observatory`) measures against Horizons; it does **not** modify `compute_state()` or fit coefficients.
- Horizons DE441 is validation-only; no DE441/SPICE production backend exists.
- ELP2000_FULL is **RESEARCH_ONLY** — parallel backend, not wired into `compute_state()`.
- No cross-layer violations documented (`cosmology_closure_report.json` → `architecture_certification`).

See also: `docs/PHASE8_ARCHITECTURE_REPORT.md`, `COSMOLOGY/README.md`

---

## Readiness for CALENDAR

```json
{
  "cosmology_status": "SCIENTIFICALLY_MATURE",
  "ready_for_calendar": true,
  "development_cycle_closed": true
}
```

CALENDAR may consume `CosmicState` as deterministic physical input. COSMOLOGY will not require further scientific foundation work before calendar model development begins.

---

## Related documents

- `docs/COSMOLOGY_VALIDATED_RANGE.md` — measured accuracy by domain and epoch
- `docs/COSMOLOGY_LIMITATIONS.md` — measured limitations register
- `docs/COSMOLOGY_MODEL_REGISTRY.md` — full model catalog
- `DATA/audits/cosmology_error_envelope.json` — consolidated error envelopes
