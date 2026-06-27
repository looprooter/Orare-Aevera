# Oracle COSMOLOGY — Phase 11 Report

## Mission

Phase 11 is a **scientific validation campaign** — not a physics upgrade. The engine was characterized across 1600–3000 (and barycentric stability 1000–10000) using frozen Horizons DE441 references. No calibration was applied.

## Methodology

1. **Frozen reference data** — `DATA/horizons/drift_validation/` (12 epochs, manifest + sha256)
2. **Angle comparisons** — geocentric apparent ecliptic (Δλ, Δβ, ΔR) via `compare_body`
3. **Vector comparisons** — heliocentric J2000 position/velocity errors (km, km/s)
4. **Barycentric stability** — mass-weighted SSB finite checks at millennial years
5. **EMB gap audit** — Earth geocenter vs estimated EMB (no EMB implementation)
6. **Lunar decomposition** — measured Moon errors + documented category estimates

Regenerate:

```bash
python scripts/fetch_drift_validation.py --all --fetch   # network for missing epochs
python scripts/generate_phase11_audit.py
pytest tests/test_phase11_drift.py tests -q
```

## Horizons provenance

- Source: NASA/JPL Horizons DE441
- Observer ecliptic: `CENTER=500@399`, `EPHEM_TYPE=OBSERVER`
- Heliocentric vectors: `CENTER=500@10`, `REF_SYSTEM=J2000`
- Manifest: `DATA/horizons/drift_validation/manifest.json`

**Partial coverage note:** Some outer-planet Horizons queries failed at 1600, 2500, and 3000 (documented in fetch logs). Audits use all successfully frozen data; absent bodies are marked `no_reference`.

## Drift behavior by body (measured)

### Inner planets (Mercury, Venus)

- Heliocentric position errors remain **&lt; 100 km** across all epochs with vector data
- Δλ RMS sub-arcminute class near J2000

### Mars

- Position error **~5–8 Mm** near J2000–2030 (VSOP87B vs DE441)
- Below **10,000 km** threshold not met at J2000; below **100,000 km** through tested modern epochs
- See `accuracy_envelope.json` for formal threshold crossings

### Jupiter–Neptune

- Dominant drift at outer epochs; Neptune position errors reach **~7 Gm** at epoch_2500 (where vector data exists)
- Confirms VSOP87 truncation envelope widens with time — expected, not a pipeline defect

### Sun

- Δλ max **~0.12°** at historical epochs; RMS **~0.06°** across campaign
- Maintains Phase 9 target class near J2000

### Moon

- Measured RMS Δλ **~0.0055°**; max **~0.014°** (epoch_1600)
- Dominant remaining geocentric error source vs planets

## Barycentric findings

- Sun–SSB distance **~1.15×10⁶ km** at J2000 (stable across 1000–10000)
- Horizons SSB Sun position error **~116 km** at J2000 (Phase 10 baseline holds)
- All barycentric stability years: **finite**, no explosions (`barycentric_stability_report.json`)

## EMB findings

- Earth geocenter vs estimated EMB offset: **~4,700 km** mean order-of-magnitude (see `emb_error_audit.json`)
- Estimated SSB shift from EMB gap: **~14 km** order-of-magnitude
- **Phase 12 justified** for Sun/SSB refinement when sub-100 km barycentric targets are required

## Lunar findings

- Meeus Ch.47 holds **&lt; 0.01°** RMS near modern epochs
- Historical epochs (1600) show larger excursions → frame + lunar theory limits
- `lunar_error_budget.json`: Phase 12 ELP2000 flagged as **meaningful** if sub-0.003° RMS required

## Formal validity statement

See `docs/PHASE11_VALIDITY.md` and `DATA/audits/scientific_validity_statement.json`.

Tested span: **1600–3000** drift epochs + **1000–10000** barycentric stability.

## Phase 12 recommendations

| Priority | Action | Evidence |
|----------|--------|----------|
| High | ELP2000 lunar backend | Moon RMS Δλ largest remaining geocentric error |
| High | EMB position in Earth/Sun path | ~4,700 km Earth–EMB gap measured |
| Medium | VSOP87 envelope documentation | Outer-planet km errors grow at future epochs |
| Low | DE441/SPICE backend | Only if sub-km dynamical truth required |

## Deliverables

| Artifact | Path |
|----------|------|
| Drift audit | `DATA/audits/drift_audit.json` |
| Accuracy envelope | `DATA/audits/accuracy_envelope.json` |
| Barycentric stability | `DATA/audits/barycentric_stability_report.json` |
| EMB audit | `DATA/audits/emb_error_audit.json` |
| Lunar budget | `DATA/audits/lunar_error_budget.json` |
| Drift curves | `DATA/audits/drift_curves/` |
| Validity statement | `DATA/audits/scientific_validity_statement.json` |
| Validity doc | `docs/PHASE11_VALIDITY.md` |
| History (append) | `planetary_accuracy_history.json`, `barycentric_accuracy_history.json` |

## Constraints honored

- No VSOP87 / Meeus / coefficient changes
- No CALENDAR / DIVINATION / AstroApp modifications
- No Horizons calibration
- **85 tests passing**
