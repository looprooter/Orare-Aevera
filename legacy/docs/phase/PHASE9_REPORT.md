# Oracle COSMOLOGY — Phase 9 Report

## Scope (not a rewrite)

Phase 9 is a **scientific fidelity upgrade** within the existing Phase 7.1 / Phase 8 architecture. No subsystem boundaries were moved, no public APIs changed, and Horizons remains validation-only.

| Layer | Status |
|-------|--------|
| `COSMOLOGY` | Planetary VSOP87B coefficient expansion only |
| `DATA` | Audit artifacts regenerated + new history reports |
| `CALENDAR/` | Untouched |
| `DIVINATION/` | Untouched |
| `AstroApp/` | Untouched |

**Stable entry points:** `CosmicEngine`, `compute_state`, `compute_planet_state`, `VSOP87Backend` → `planet_pipeline.compute_vsop87b_planet_state`.

## Problem

Pre-Phase 9 planetary accuracy was dominated by **coefficient truncation**, not pipeline design:

- Planets used **L0-only** longitude series (plus B0–B1, R0–R1).
- Outer-planet heliocentric vector errors reached tens of millions of km.
- Scorecard `planetary_position_accuracy` ≈ **43%**.

Sun (≈ 0.07° max Δλ) and Moon (≈ 0.005° RMS Δλ) were already within target via the proven Earth/Meeus paths.

## Solution

1. **Fetched full VSOP87B L/B/R** from IMCCE for all eight bodies (`scripts/parse_vsop87d_imcce.py`).
2. **Wired expanded series** into the existing `planet_pipeline` (planets only).
3. **Preserved legacy Earth** L0–L2 / B0 / R0–R1 from `vsop87_data.py` for the Sun geocentric path (expanded Earth series is stored but not yet switched in production).
4. **Fixed evaluation units:** IMCCE planet L coefficients are in **physical radians**; applying the legacy `1e-8` scale + mean-longitude hack caused multi-degree errors after expansion.

## Coefficient levels (production)

| Body | Longitude | Latitude | Radius | Notes |
|------|-----------|----------|--------|-------|
| Earth | L0–L2 | B0 | R0–R1 | Legacy `vsop87_data.py`, `1e-8` rad scale |
| Mercury–Uranus | L0–L4 | B0–B3 | R0–R3 | IMCCE VSOP87B, physical units |
| Neptune | L0–L3 | B0–B3 | R0–R3 | No L4 in published series |

Full term counts: `docs/PHASE9_COEFFICIENT_AUDIT.md`, `COSMOLOGY/models/vsop87b/term_counts.json`.

## Results (vs frozen Horizons DE441)

### Scorecard

| Metric | Pre-Phase 9 | Phase 9 |
|--------|-------------|---------|
| Sun accuracy | 93.7% | **93.7%** (maintained) |
| Moon accuracy | 99.6% | **99.6%** (maintained) |
| Planetary position | **43.2%** | **99.3%** |
| Planetary velocity | 0% | **97.8%** |
| Overall | 59.1% | **97.6%** |

### J2000 heliocentric vector errors (km)

| Body | Pre-Phase 9 (approx.) | Phase 9 |
|------|----------------------|---------|
| Mars | ~14.6 M | **5,516** |
| Jupiter | ~25.2 M | **5,871** |
| Saturn | ~104 M | **99,969** |
| Uranus | ~123 M | *(see vector report)* |
| Neptune | *(dominated)* | *(see vector report)* |
| Mercury | ~1.9 M | **71** |

Long-term drift samples: `DATA/audits/velocity_stability_report.json`.

### Sun / Moon longitude (maintained)

- Sun RMS Δλ: **0.063°** (max 0.125° at 1900 epoch)
- Moon RMS Δλ: **0.0036°** (max 0.005°)

## Deliverables

| Artifact | Path |
|----------|------|
| Coefficient audit | `docs/PHASE9_COEFFICIENT_AUDIT.md` |
| This report | `docs/PHASE9_REPORT.md` |
| Vector validation | `DATA/audits/vector_validation_report.json` |
| Planetary accuracy history | `DATA/audits/planetary_accuracy_history.json` |
| Velocity stability | `DATA/audits/velocity_stability_report.json` |
| Scorecard | `DATA/audits/scorecard.json` |
| Theory registry (per-body provenance) | `DATA/reference/theory_registry.json` |

## Regenerate

```bash
python scripts/parse_vsop87d_imcce.py      # re-fetch IMCCE coefficients (optional)
python scripts/generate_phase9_audit.py    # audit artifacts + scorecard
pytest tests -q
```

## Constraints honored

- No Horizons calibration or coefficient fitting.
- Published VSOP87B values only.
- Single pipeline: `compute_planet_state` → VSOP87B L/B/R → Cartesian → FD velocity.

## Deferred (future phases)

- Phase 10: barycentric engine
- Phase 11: long-term drift validation
- Phase 12: full ELP2000 lunar
- Phase 13: optional DE441/SPICE backend
- Phase 14: calendar generation
- Earth expanded-series cutover (requires barycentric / Sun-path review)
