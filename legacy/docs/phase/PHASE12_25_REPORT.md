# Phase 12.25 Report — ELP Reference Frame Audit

## Mission

Characterize **what coordinate frame** Oracle's ELP implementation produces, and **what transformation chain** should logically follow — without production changes, fitting, or calibration.

## Executive conclusion

**Conclusion B + C:**

- **(B)** Oracle's ELP **series evaluation and frame semantics match IMCCE**; the production export path applies only a **subset** of the documented IMCCE post-chain (accumulated precession + latitude sign flip, **no p,q**).
- **(C)** Oracle and IMCCE outputs are **not directly comparable to JPL Horizons DE441 apparent ecliptic** without a DE441-compatible apparent pipeline; measured ~1.82° J2000 longitude gap and latitude convention differences persist at the ELP-reference / ELP-precession layers.

**Not conclusion A:** measured Oracle–IMCCE parity at every stage and under every p,q variant rules out an independent Oracle implementation error.

## Priority 1 — Coordinate semantics (`elp_reference_frame_audit.json`)

### What Oracle Stage 0 actually is

**ELP2000-82B internal reference frame** (Chapront series frame):

- λ: sum of longitude series (arcsec) + W1 → degrees
- β: sum of latitude series (arcsec) → degrees, **native ELP sign**
- r: km → AU
- **Before** Laskar p,q rotation and **before** `accumulated_precession_arcsec(T)`

This matches IMCCE `compute_imcce_spherical_arcsec` to machine precision at J2000.

### Candidate frame comparison (mean |Δλ| vs Horizons, 4 golden epochs)

| Interpretation | Mean |Δλ| |
|----------------|----------|
| ELP internal (Stage 0) | ~5.28° |
| ELP accumulated precession (production λ path) | ~5.10° |
| J2000 dynamical (post p,q) | ~118.8° |
| IAU mean ecliptic (post p,q + IAU) | ~118.7° |

At **J2000** specifically:

| Interpretation | Δλ | Δβ |
|----------------|-----|-----|
| Stage 0 raw | +1.819° | −9.563° |
| Production (precession + lat flip) | +1.819° | −0.778° |
| Post forward p,q | +123.984° | −18.970° |
| Horizons | 223.324° | +5.171° |

Production improves **latitude** agreement via sign flip; longitude gap is unchanged at J2000 (precession ≈ 0).

## Priority 2 — Documentation trace (`elp_documentation_trace.json`)

### What elp82b_2 claims to output (evidence: `DATA/reference/elp82b/README`)

- Geocentric lunar λ, β, distance from summed ELP2000-82B series (arcsec / km)
- Coordinate systems and post-processing defined in notice **elp82b.ps** (not bundled)
- Fortran `elp82b_2` computes ephemerides from 36 coefficient files

### What Oracle currently outputs

| Path | Frame claim | Operations |
|------|-------------|------------|
| Audit Stage 0 | ELP internal reference | Series + W1 only |
| Production `elp2000_geocentric_moon` | MEAN_ECLIPTIC_OF_DATE | + accumulated precession on λ; **negate** β; **no p,q** |

### Implementation gap (documented, measured)

1. Production **skips p,q** (present in IMCCE Fortran post-chain)
2. Production uses ELP precession polynomial **without** prior p,q rotation
3. Latitude sign inversion at export (non-IMCCE)
4. Minor serie A/B eccentricity factors (sub-arcsec at |T| < 0.5 cy)

## Priority 3 — p,q investigation (`elp_pq_audit.json`)

| Variant | Role | Horizons vs raw |
|---------|------|-----------------|
| A — No p,q | Raw ELP frame | **Best** (baseline) |
| B — Forward p,q | IMCCE J2000 dynamical | **Degrades** (~−74° mean improvement metric) |
| C — Inverse p,q | Wrong-direction test | Does not recover Horizons |
| D1/D2/D3 — Partial p, q, no-tw | Component isolation | Does not recover Horizons |

**Oracle–IMCCE parity:** preserved under **all** variants (< 10⁻³ arcsec at J2000).

### p,q diagnosis

| Question | Measured answer |
|----------|-----------------|
| Required? | **Yes** for IMCCE J2000 dynamical ecliptic output (per README / notice) |
| Inverted? | **No** — inverse does not help Horizons |
| Already embedded? | **No** — not in Oracle production path |
| Partially duplicated? | **No** — series do not include p,q |
| Misapplied? | **Yes** — forward p,q before Horizons compare without full DE441 apparent chain **increases** error |

## Priority 4 — Coordinate lineage (`elp_coordinate_lineage.json`)

```
Published ELP2000-82B series (VI/79 coefficients)
        ↓  sum series + W1; arguments at T
Oracle Stage 0 — ELP_INTERNAL_REFERENCE
        ↓  [Production] +accumulated_precession; negate β  → MEAN_EQUINOX_OF_DATE (ELP)
        ↓  [Audit Stage 1] Laskar p,q rotation              → J2000_MEAN_DYNAMICAL (~122° Δλ)
        ↓  [Audit Stage 2] IAU 2006 precession              → MEAN_ECLIPTIC_OF_DATE (IAU)
        ↓  [Audit Stage 3] IAU 2000B nutation               → TRUE_ECLIPTIC_OF_DATE
        ↓  [Audit Stage 4] Meeus aberration hook            → +~17″ Δλ
        ↓  [Audit Stage 5] diagnostic terminus
Horizons DE441 comparison — ECLIPTIC_OF_DATE apparent
```

Every transition documents mathematical operation, frame before/after, and measured J2000 effect size in the JSON artifact.

## Answers to success criteria

| Question | Answer |
|----------|--------|
| What frame does ELP actually produce? | **ELP2000-82B internal reference** at Stage 0; production adds **ELP accumulated precession** on λ only |
| What frame does IMCCE describe? | Same series frame → **p,q** → J2000 dynamical → optional FK5 → **ELP precession** for of-date |
| Is Oracle interpreting ELP correctly? | **Series yes** (≈ IMCCE); **production export is an incomplete IMCCE post-chain** |
| Is p,q required / inverted / duplicated / misapplied? | **Required (IMCCE), not embedded (Oracle), not duplicated, misapplied for Horizons** |
| Remaining Horizons discrepancy source? | **Frame/convention mismatch** (~1.8° λ at J2000); not Oracle-specific implementation error |

## Explicit conclusion choice

**B) Oracle frame interpretation correct but transformation chain incomplete**

Supported by: documentation trace, Oracle≈IMCCE at all stages, production skips p,q.

**C) Oracle and IMCCE produce a frame not directly comparable to Horizons**

Supported by: persistent ~1.82° Δλ at J2000 on ELP-reference and ELP-precession paths; Meeus/Horizons agree to ~0.005°.

## Architectural compliance

- `compute_state()` unchanged; Meeus production lunar model preserved
- No coefficient changes, Horizons fitting, or ELP promotion
- Diagnostic artifacts only

## Artifacts

| File | Status |
|------|--------|
| `DATA/audits/elp_reference_frame_audit.json` | ✓ |
| `DATA/audits/elp_documentation_trace.json` | ✓ |
| `DATA/audits/elp_pq_audit.json` | ✓ |
| `DATA/audits/elp_coordinate_lineage.json` | ✓ |
| `docs/PHASE12_25_REPORT.md` | ✓ |
| `scripts/generate_phase12_25_audit.py` | ✓ |
| `tests/test_phase12_25.py` | ✓ |
