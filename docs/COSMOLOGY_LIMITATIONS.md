# COSMOLOGY Limitations Register

**Phase 13 — Measured limitations only**  
Every entry cites an existing audit. No speculation.

---

## Planetary / VSOP87B

### VSOP87 drift grows at distant epochs

**Finding:** Outer-planet heliocentric position errors reach tens of thousands of km and sub-degree to multi-degree longitude drift at epochs 1700–3000 CE.

**Evidence:**
- Jupiter RMS position error 19,010 km; Neptune RMS 46,955 km (`drift_audit.json` → `summary_by_body`)
- Venus max \|Δλ\| 3.601° at epoch 2500 (`drift_audit.json`)
- `accuracy_envelope.json` — position errors classified up to 100,000 km band at distant epochs

**Impact:** Production accuracy degrades outside near-J2000 window; acceptable for calendar symbolic use within 1600–3000 validated range with documented envelopes.

---

### No DE441/SPICE production backend

**Finding:** The Aevaran Engine has no runtime DE441 or SPICE kernel ephemeris backend in production.

**Evidence:**
- `scientific_validity_statement.json` — disclaimer: measured against frozen Horizons exports, no calibration
- `cosmology_capabilities.json` → `explicitly_not_production`: `"Horizons DE441 import or calibration"`, `"SPICE kernel backend"`
- `COSMOLOGY/models/registry.json` — only VSOP87B listed as planetary implementation

**Impact:** All production positions derive from analytical theories (VSOP87B, Meeus), not numerical ephemerides.

---

### Horizons is validation-only

**Finding:** NASA/JPL Horizons DE441 data is used exclusively for Observatory comparison; coefficients are never fitted to Horizons output.

**Evidence:**
- `scientific_validity_statement.json` — `"No calibration was applied"`
- `elp_closure_report.json` — disclaimer: no Horizons calibration
- `cosmology_closure_report.json` → `architecture_certification.horizons_used_for`: validation and comparison only

**Impact:** Reported Δ values are honest model-vs-reference gaps, not post-hoc corrections.

---

## Lunar

### Meeus lunar theory is not ELP2000-level

**Finding:** Meeus Ch. 47 is a truncated semi-analytical theory; it achieves sub-arcminute Horizons agreement but is not a full ELP2000-class ephemeris.

**Evidence:**
- Meeus RMS Δλ 0.005473° vs Horizons (`drift_audit.json`, `lunar_model_recommendation.json`)
- ELP2000_FULL parallel backend RMS Δλ 83.79° vs same Horizons grid (`elp_closure_report.json`, `phase12_scientific_audit.json`)
- Aevaran ELP matches IMCCE at machine precision but raw ELP vs Horizons ~1.82° at J2000 (`elp_closure_report.json` → phase12_2)

**Impact:** Production Moon is suitable for the Aevaran Engine's validated use case; ELP-level accuracy would require frame-chain work beyond current production scope.

---

### ELP2000_FULL is research-only

**Finding:** Full ELP2000-82B backend exists but is not promoted to production and is not wired into `compute_state()`.

**Evidence:**
- `elp_readiness_assessment.json` — `ELP2000_FULL.category`: `RESEARCH_ONLY`, `production_suitability`: false
- `lunar_model_recommendation.json` — `recommended_model`: `MEEUS_CH47`; ELP fails promotion criteria
- `cosmology_capabilities.json` — ELP listed under `research_only_capabilities`

**Impact:** Calendar development must not assume ELP production availability.

---

## Solar / Earth

### Earth heliocentric state dominates Sun error

**Finding:** ~88.2% of Sun longitude RMS on the drift grid is attributable to the Earth model; Earth–Sun longitude correlation r ≈ 0.9997.

**Evidence:**
- `solar_phase12_5_summary.json` → `question_1_percentage_breakdown.earth_model_pct`: 88.22
- `solar_phase12_5_summary.json` → `question_3_primary_limit.label`: `"Earth model limited"`
- `solar_earth_dependency.json` — correlation evidence (Phase 12.5)

**Impact:** Improving Sun accuracy requires improving Earth heliocentric ephemeris, not primarily aberration or frame handling.

---

### Sun stored in ECLIPTIC_J2000; validation applies precession/nutation

**Finding:** Production stores Sun in J2000 ecliptic with Meeus aberration; Observatory converts to apparent ecliptic of date for Horizons comparison.

**Evidence:**
- `accuracy_report.json` — Sun epochs: `engine_frame`: `ECLIPTIC_J2000`, `external_frame`: `ECLIPTIC_OF_DATE`, `conversion_applied`: true
- `solar_frame_audit.json` — frame determination (Phase 12.5)
- `solar_phase12_5_summary.json` → question_3 evidence.frame_determination

**Impact:** Apparent-of-date Sun requires orientation pipeline; raw engine Sun is not directly Horizons-comparable without conversion.

---

### Sun drift at distant epochs

**Finding:** Full drift grid Sun RMS Δλ 0.554°; max 1.570° at epoch 3000.

**Evidence:**
- `drift_audit.json` → `summary_by_body.sun`
- `solar_phase12_5_summary.json` → `measured_baseline.sun_rms_delta_lambda_deg_full_grid`

**Impact:** Near-J2000 Sun accuracy (~0.005°) does not extrapolate to multi-century horizons without envelope awareness.

---

## Earth reference

### Earth uses geocenter rather than full EMB production path

**Finding:** `compute_state()` default Earth reference is geocenter via VSOP87B; EMB utilities exist but are additive, not default.

**Evidence:**
- `cosmology_closure_report.json` → production_configuration.earth: `"VSOP87B heliocentric (legacy production path)"`
- `cosmology_capabilities.json` → `explicitly_not_production`: `"EMB as default Earth reference in compute_state()"`
- Phase 12 EMB utilities documented as additive in `COSMOLOGY/README.md`

**Impact:** Barycentric and lunar precision limits tied to geocenter-centric Earth model choice.

---

## Barycentric

### Barycentric position errors at J2000

**Finding:** Sun@SSB position error ~116 km; Earth@SSB ~1,001 km vs Horizons DE441 at J2000.

**Evidence:**
- `barycentric_validation_report.json` → `bodies.sun.epochs.j2000.position_error_km`: 116.31
- `barycentric_validation_report.json` → `bodies.earth.epochs.j2000.position_error_km`: 1000.71

**Impact:** SSB suitable for structural barycentric views; sub-km SSB precision not achieved with current mass-weighted VSOP87 states.

---

### Earth@SSB error larger than Sun@SSB

**Finding:** Earth barycentric vector error exceeds Sun barycentric error by ~8× at J2000.

**Evidence:**
- Same `barycentric_validation_report.json` J2000 entries above
- `cosmology_error_envelope.json` → `barycentric_envelope`

**Impact:** Earth-relative barycentric applications should use documented ~1,000 km envelope.

---

## Orientation

### IAU 2000B nutation is truncated theory

**Finding:** Production uses IAU 2000B (77-term truncated nutation), not full IAU 2000A.

**Evidence:**
- `COSMOLOGY/models/registry.json` — `id: iau2000b`, role: nutation in longitude and obliquity
- `DATA/reference/theory_registry.json` — provenance documentation

**Impact:** Sub-milliarcsecond nutation precision not claimed; adequate for current validation envelopes.

---

## Summary

| Limitation | Severity for CALENDAR | Audit |
|------------|----------------------|-------|
| VSOP87 distant-epoch drift | Documented envelope | `drift_audit.json` |
| No DE441/SPICE backend | By design | `scientific_validity_statement.json` |
| Meeus not ELP-class | Sub-arcminute OK | `lunar_model_recommendation.json` |
| Sun error Earth-dominated | Known, bounded | `solar_phase12_5_summary.json` |
| Geocenter default Earth | Architectural | `cosmology_closure_report.json` |
| SSB ~116 km Sun error | Structural use OK | `barycentric_validation_report.json` |

None of these limitations block CALENDAR development; they define the scientific envelope within which symbolic time structures may be computed.
