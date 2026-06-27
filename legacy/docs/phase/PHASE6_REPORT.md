# Oracle Astronomy Engine — Phase 6 Report

Scientific accuracy audit, constants/theory registries, stability, and reproducibility.

## Deliverables

| Item | Location |
|------|----------|
| Full accuracy report | `COSMOLOGY/accuracy/accuracy_report.json` |
| Human summary | `COSMOLOGY/accuracy/SUMMARY.md` |
| Error budget | `COSMOLOGY/accuracy/error_budget.json` |
| Constants registry | `COSMOLOGY/reference/constants_registry.json` |
| Theory registry | `COSMOLOGY/reference/theory_registry.json` |
| Stability report | `COSMOLOGY/stability/stability_report.json` |
| Time audit | `COSMOLOGY/time/time_audit.json` |
| Time systems doc | `docs/TIME_SYSTEMS.md` |
| Frame systems doc | `docs/FRAME_SYSTEMS.md` |
| Reproducibility manifest | `COSMOLOGY/reference/reproducibility_manifest.json` |
| Observatory scorecard | `COSMOLOGY/observatory/scorecard.json` |

## Regenerate

```bash
poetry run python scripts/generate_phase6_audit.py
```

## Key findings

### Sun & Moon (production quality)

At four validation epochs (J2000, Oracle Epoch, winter solstice 2012, Blue Moon 2026) vs frozen Horizons DE441:

- **Moon** — max |Δλ| ≈ 0.004° (~15 arcsec)
- **Sun** — max |Δλ| ≈ 0.073° with Observatory frame harmonization (precession + nutation)

### Planets (documented limitations)

VSOP87 longitude-only series with **distance placeholder 1 AU** produce large Δλ and Δd vs Horizons. This is expected and recorded in `error_budget.json` — not hidden or tuned.

### Structural stability

Years 1000–10000: no NaNs, finite coordinates. Year 10000 uses a linear TT bridge when UTC `datetime` is out of range (`COSMOLOGY.time.j2000.jd_tt`).

### Scorecard

`overall_accuracy_score` is dominated by Sun/Moon when planets use placeholder distances. See `per_body_longitude_score` for breakdown.

## Architectural rule

No calibration against Horizons. Validation measures only.

## Tests

46 tests pass, including `tests/test_long_term_stability.py` and `tests/test_phase6_audit.py`.
