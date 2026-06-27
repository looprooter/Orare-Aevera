# Phase 12.2 Report — ELP2000 Transformation & Observatory Audit

## Mission

Phase 12.2 is **diagnostic only**. No coefficient fitting, calibration, or production changes were applied.

Objective: establish a complete scientific audit trail showing **where divergence enters** the comparison chain among:

- Oracle `ELP2000_FULL`
- IMCCE reference port (`elp_imcce_reference.py`)
- NASA/JPL Horizons DE441

## Executive conclusion

**Conclusion B (+ C for Horizons longitude at J2000):**

- **(B)** Oracle implementation matches IMCCE through **every** transformation stage (machine precision at J2000; ≤ ~4 arcsec at Blue Moon 2026 after vector amplification).
- **(C)** Oracle and IMCCE **both** differ from Horizons at J2000 by a shared **~1.82° longitude** and **~9.56° latitude** gap at **raw ELP output** (stage 0). This is not Oracle-specific.
- Applying the standard IAU p,q → precession → nutation → aberration ladder **does not** close the Horizons gap; it **increases** longitude error from ~1.8° to ~124° at J2000. The missing piece is not “turn on IAU transforms blindly” but the **correct ELP→apparent frame chain** (ELP uses its own reference frame and accumulated-precession convention; Horizons uses DE441 apparent ecliptic of date).

**Not conclusion A:** no evidence of a standalone Oracle implementation bug independent of IMCCE.

## Artifacts

| File | Purpose |
|------|---------|
| `DATA/audits/elp_transformation_ladder.json` | Per-stage λ, β, distance vs Horizons |
| `DATA/audits/elp_golden_validation.json` | Oracle vs IMCCE at golden epochs |
| `DATA/audits/elp_validity_window.json` | IMCCE parity + raw Horizons tiers |
| `DATA/audits/elp_correction_breakdown.json` | Per-correction magnitude and Horizons impact |

Generator: `scripts/generate_phase12_2_audit.py`

## Priority 1 — Transformation ladder

Cumulative stages (0→5) measured at J2000, Oracle Epoch, Winter Solstice 2012, Blue Moon 2026, 1600, 1900, 2030.

### J2000 measured results (Oracle; IMCCE identical within 10⁻⁷ arcsec)

| Stage | λ (deg) | Δλ vs Horizons | Δβ vs Horizons | Material? |
|-------|---------|----------------|----------------|-----------|
| 0 Raw ELP | 225.143 | **+1.819°** | **−9.563°** | Baseline theory/frame gap |
| 1 + p,q | 347.308 | +123.984° | −18.970° | **Large degradation** |
| 2 + precession | 347.116 | +123.792° | −18.968° | ~0.18° incremental; net still wrong |
| 3 + nutation | 347.115 | +123.791° | −18.968° | ~sub-arcsec incremental |
| 4 + aberration | 347.115 | +123.791° | −18.968° | ~17 arcsec incremental (Meeus hook) |
| 5 Apparent | 347.115 | +123.791° | −18.968° | Same as stage 4 (terminus) |

Horizons reference: λ = 223.324°, β = +5.171°.

**Finding:** Stage 0 is closest to Horizons in longitude. **Stage 1 (p,q)** is the largest single-step change (~122° correction magnitude) and moves **away** from Horizons. Stages 2–5 are negligible vs the p,q mismatch.

Mean Horizons longitude “improvement” across epochs (`elp_transformation_ladder.json` summary):

| Stage | Mean Δλ improvement |
|-------|---------------------|
| p,q | **−74.0°** (degradation) |
| precession | −0.00026° |
| nutation | −0.00079° |
| aberration | +0.0016° |

## Priority 2 — Golden validation (Oracle vs IMCCE)

Golden epochs: J2000, Oracle Epoch, Winter Solstice 2012, Blue Moon 2026.

| Epoch | Raw Δλ (arcsec) | Pass (≤ 2″ raw / ≤ 5″ transformed) |
|-------|-----------------|--------------------------------------|
| J2000 | < 10⁻⁴ | ✓ all stages |
| Oracle Epoch 2012 | ~0.26 | ✓ |
| Winter Solstice 2012 | ~0.26 | ✓ |
| Blue Moon 2026 | ~1.27 raw; ~4.0 after p,q | ✓ (within 5″ vector threshold) |

**Oracle still matches IMCCE after every transformation stage** within documented thresholds.

## Priority 3 — Validity window

Dual classification (see `elp_validity_window.json`):

**IMCCE parity (stage 0 raw):**

- **RECOMMENDED:** |T| ≤ 0.3 cy and |Δλ_Oracle−IMCCE| ≤ 2 arcsec
- **ACCEPTABLE:** |T| ≤ 1.0 cy and ≤ 5 arcsec
- **UNSUPPORTED:** |T| > 1 or catastrophic series (1600–3000 drift grid)

**Horizons raw (stage 0 vs DE441):**

- **RECOMMENDED:** |T| ≤ 0.3 cy, |Δλ| < 3°, |Δβ| < 10° (documents residual gap, not sub-arcsec accuracy)
- J2000 qualifies for Horizons-RECOMMENDED on longitude only; latitude gap remains explicit
- **UNSUPPORTED:** |T| ≳ 1 (Poisson blow-up)

Error growth is **not hidden**: distant epochs show negative distances, |β| ≫ 90°, and Oracle–IMCCE parity loss at |T| > 1.

## Priority 4 — Correction breakdown

Per-correction absolute magnitude and Horizons impact (`elp_correction_breakdown.json`):

| Correction | Mean |Δλ| (arcsec) | Mean Horizons Δλ improvement |
|------------|----------------------|------------------------------|
| p,q rotation | ~438,000″ | **−74°** (degradation) |
| precession | ~652″ | −0.00026° |
| nutation | ~11″ | −0.00079° |
| aberration | ~11″ | +0.0016° |

**Dominant measured effect:** p,q rotation (largest magnitude, largest Horizons degradation). Among steps with positive improvement, aberration ranks first — but the effect is ~0.0016° and does not address the ~1.8° baseline gap.

## Answers to success criteria

| Question | Answer |
|----------|--------|
| Does Oracle ELP still match IMCCE after every stage? | **Yes** (golden validation) |
| Which stage reduces Horizons discrepancy most? | **None reduce it.** Raw stage 0 is best; p,q makes it worse |
| Validity window? | IMCCE parity: |T| ≲ 0.3 cy RECOMMENDED; Horizons: ~1.8° λ gap at J2000 persists at raw stage |
| Remaining discrepancy cause? | **Frame handling + theory convention**, not Oracle implementation error |

## Architectural compliance

- `compute_state()` unchanged; Meeus remains production lunar model
- `recommended_lunar_model()` → `MEEUS_CH47`
- No Horizons calibration or coefficient fitting
- ELP remains experimental / validation-only

## Explicit conclusion choice

**B) Oracle implementation matches IMCCE but frame pipeline incomplete**

Supported by: golden tests, ladder Oracle–IMCCE columns identical through stage 5.

**C) Oracle and IMCCE agree but both differ from Horizons due to theory/frame limitations**

Supported by: shared ~1.82° / ~9.56° raw-stage J2000 gap; IAU ladder misaligned with ELP output convention.

**Not A:** Oracle-specific implementation error is not indicated by measured data.
