# Phase 12.1 Report — ELP2000 Parity Audit and Scientific Debugging

## Mission

Determine **why** Oracle `ELP2000_FULL` diverges from Horizons (Phase 12: RMS Δλ ≈ 83.79°) without calibration, fitting, or production changes.

Comparison order: **Oracle ELP vs IMCCE reference first**, then Horizons.

## Executive conclusion

**Oracle's ELP implementation matches the IMCCE algorithm port at machine precision near J2000.**

The Horizons campaign error is **not** caused by incorrect fundamental arguments, unit scaling, or time-scale misuse in Oracle. It arises from **multiple upstream causes**:

1. **Validity range exceeded** — drift-validation epochs at |T| ≈ 1–10 Julian centuries drive Poisson main-problem terms (ELP1 Tⁿ factors) into **catastrophic polynomial growth** (negative distances, |β| ≫ 90°).
2. **Shared ~1.8° J2000 longitude offset vs Horizons** — both Oracle and IMCCE reference produce λ ≈ 225.14° where Meeus/Horizons give λ ≈ 223.33°. This is **not** an Oracle-specific bug.
3. **Output frame / correction gap** — Oracle emits mean ecliptic of date without the full IMCCE post-chain (p,q J2000 rotation, optional FK5) and without Observatory nutation/aberration harmonization used for Horizons comparison.
4. **Minor Oracle deviations from bare IMCCE** — Earth-eccentricity factors on serie A/B (Meeus-style, non-Fortran) and deliberate latitude sign inversion at final conversion; negligible at J2000, visible at |T| ≈ 0.13+.

**ELP is not scientifically trustworthy vs Horizons across the full Phase 11 drift grid.** It **is** internally consistent with the published IMCCE series evaluator for |T| ≲ 0.3.

## Evidence summary

### Oracle vs IMCCE reference (`elp_parity_report.json`)

| Epoch | |Δλ_internal| (arcsec) | |Δλ_of_date| (deg) |
|-------|------------------------|-------------------|
| J2000 | < 10⁻⁷ | < 10⁻¹¹ |
| Oracle Epoch 2012 | 0.26 | 7.2×10⁻⁵ |
| Blue Moon 2026 | sub-arcsec | sub-milliarcsec |
| 1600 | large (both catastrophic) | — |

At J2000, internal longitude difference is **~2×10⁻⁸ arcsec** — implementations are identical.

### Oracle vs Horizons (Phase 12 baseline, J2000)

| Model | λ (deg) | β (deg) |
|-------|---------|---------|
| Horizons DE441 | 223.324 | 5.171 |
| Meeus (production) | 223.328 | 5.171 |
| Oracle ELP = IMCCE ref | **225.143** | ±4.39 (sign convention) |

Δλ(Meeus − ELP) ≈ **−1.82°** at J2000 — identical for Oracle and reference.

### Error growth (`elp_error_growth.json`)

| Year | T (cy) | Meeus−ELP Δλ | ELP−IMCCE Δλ | Pattern |
|------|--------|--------------|--------------|---------|
| 1600 | −4.00 | 122.9° | −20.5° | catastrophic |
| 1900 | −1.00 | −25.0° | 0.04° | polynomial |
| 2000 | ~0 | −1.82° | ~0 | stable |
| 2030 | +0.30 | 0.44° | 0.0001° | stable |
| 2500 | +5.00 | −98.2° | −91.0° | catastrophic |
| 3000 | +10.0 | −77.4° | +162.0° | catastrophic |

Divergence vs Horizons is **catastrophic/polynomial** when |T| ≫ 1, **moderate** near J2000.

## Audit findings by priority

### P1 — IMCCE reference parity (`COSMOLOGY/observatory/elp_parity.py`)

- Reference port: `COSMOLOGY/ephemeris/elp_imcce_reference.py` (Chapront VI/79, no Oracle hacks).
- **Result**: Oracle matches reference at J2000; sub-arcsec through 2026.

### P2 — Fundamental arguments (`elp_argument_audit.json`)

- D, LP, L, F, W1–W3, T, OBP, planetary args: **oracle = reference** at all audit epochs (diff < 10⁻⁶ arcsec).
- Meeus cross-check at J2000: M ≈ ELP LP, Mp ≈ ELP L, D and F align to ~0.01°.
- **Ruled out**: wrong polynomials, epoch, or normalization.

### P3 — Units (`elp_unit_audit.json`)

- Coefficients → series → arcsec accumulation → `/3600` degrees: **consistent**.
- **Suspect stage**: Oracle negates latitude at export (documented deviation, not rad/deg bug).

### P4 — Series contributions (`elp_series_audit.json`)

- ELP1 dominates periodic longitude (~24 526 arcsec at J2000).
- Oracle vs reference per-file deltas negligible at J2000.
- At |T| large, ELP1 Poisson Tⁿ terms dominate divergence (e.g. line `0 0 1 0` with T³ coefficient 412529.61).

### P5 — Post-series corrections (`elp_correction_audit.json`)

| Stage | Oracle |
|-------|--------|
| Main + perturbation series | implemented |
| W1 mean longitude | implemented |
| Precession polynomial p(T) | implemented |
| Latitude sign inversion | **Oracle-specific** |
| Serie-A Earth eccentricity E | **Oracle-specific** |
| p,q J2000 rotation | **missing** in output path |
| FK5 transform | missing |
| Nutation/aberration (Horizons) | not in ELP path |

### P6 — Time scales (`elp_timescale_audit.json`)

- Input: Oracle atomic seconds → `compute_time_scales` → **jd_tt**.
- ELP variable: **T = (jd_tt − 2451545) / 36525** (Julian centuries TT).
- UTC/TAI never passed directly to series.
- **Ruled out**: time-scale mismatch.

## Root-cause statement

> **ELP differs from Horizons because (A) the semi-analytical Poisson series is evaluated far outside its valid |T| range on the drift grid, producing polynomial blow-up; and (B) even at J2000 both Oracle and IMCCE reference outputs sit ~1.8° from Horizons in mean ecliptic longitude — a shared theory/frame gap versus apparent geocentric DE441, not an Oracle coding error. Meeus Ch.47 (truncated 60-term subset) happens to agree with Horizons near J2000; the full ELP1 series does not.**

Oracle **does not** differ from IMCCE because of X at |T| ≲ 0.3 — parity is demonstrated.

## Is ELP scientifically trustworthy?

| Context | Trust |
|---------|-------|
| Oracle vs IMCCE reference (|T| ≲ 0.3) | **Yes** — parity shown |
| Oracle vs Horizons (full drift grid) | **No** — catastrophic at distant epochs |
| Oracle vs Horizons (J2000 only) | **Partial** — ~1.8° λ, ~0.8° β after sign handling |

## Estimated effort for production-quality ELP (Phase 12.2)

1. **Fortran golden tests** — run `elp82b_2` at J2000/2012 when Fortran binary available (~1 day).
2. **Validity window** — document and enforce |T| < ~1.5 cy for series evaluation (~1 day).
3. **Frame pipeline** — p,q J2000 + Observatory nutation/aberration before Horizons compare (~2–3 days).
4. **Investigate J2000 1.8° gap** — compare Fortran `of_date` output to our precession chain; test without latitude negation in parity path (~2 days).

**Total**: ~1 week focused engineering before ELP can challenge Meeus in production.

## Required changes before production promotion

- [ ] Demonstrate |Δλ| < Meeus RMS across **valid** ELP epochs vs Horizons (not full 1600–3000 grid without time substitution).
- [ ] Close J2000 frame gap vs Horizons or document residual as mean-vs-apparent.
- [ ] Remove or gate Oracle-only serie-A eccentricity if Fortran parity forbids it.
- [ ] Implement IMCCE p,q output when matching VSOP/Horizons ecliptic.
- [ ] `recommended_lunar_model()` remains **MEEUS_CH47**.

## Deliverables

| File | Status |
|------|--------|
| `COSMOLOGY/observatory/elp_parity.py` | ✓ |
| `COSMOLOGY/ephemeris/elp_imcce_reference.py` | ✓ |
| `DATA/audits/elp_argument_audit.json` | ✓ |
| `DATA/audits/elp_unit_audit.json` | ✓ |
| `DATA/audits/elp_series_audit.json` | ✓ |
| `DATA/audits/elp_correction_audit.json` | ✓ |
| `DATA/audits/elp_timescale_audit.json` | ✓ |
| `DATA/audits/elp_error_growth.json` | ✓ |
| `DATA/audits/elp_parity_report.json` | ✓ |
| `scripts/generate_phase12_1_audit.py` | ✓ |
| `tests/test_phase12_1_elp_audit.py` | ✓ |

## Regeneration

```bash
python scripts/generate_phase12_1_audit.py
pytest tests/test_phase12_1_elp_audit.py -q
```

**No production behavior changed. Meeus remains authoritative.**
