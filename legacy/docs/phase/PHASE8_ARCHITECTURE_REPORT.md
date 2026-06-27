# Phase 8 — Architectural Reorganization Report

## Goal

Reorganize Oracle into explicit subsystem boundaries while preserving all functionality and tests. No astronomy math changes.

## What changed

### New top-level packages (repo root = Oracle product root)

| Package | Status | Purpose |
|---------|--------|---------|
| `COSMOLOGY/` | Existing, refined | Physical celestial mechanics only |
| `CALENDAR/` | **Skeleton** | `CalendarState`, `CalendarEngine`, `CalendarModel`; `models/calendar_v1.0/` docs |
| `DIVINATION/` | **Skeleton** | `DivinationState`, `DivinationEngine` |
| `DATA/` | **New** | All non-code JSON artifacts |
| `AstroApp/` | Unchanged | UI layer (equivalent to `/UI` in diagrams) |

### DATA layer migration

Artifacts moved from `COSMOLOGY/` into `DATA/`:

| Old location | New location |
|--------------|--------------|
| `COSMOLOGY/observatory/external_data/horizons_*.json` | `DATA/horizons/` |
| `COSMOLOGY/observatory/external_data/horizons_vectors/` | `DATA/horizons/vectors/` |
| `COSMOLOGY/observatory/external_data/blue_moon_*.json`, etc. | `DATA/validation/` |
| `COSMOLOGY/reference/*.json` (registries, J2000 archive) | `DATA/reference/` |
| `COSMOLOGY/reference/validation_history/` | `DATA/validation/history/` |
| `COSMOLOGY/accuracy/*.json`, `SUMMARY.md` | `DATA/audits/` |
| `COSMOLOGY/observatory/scorecard.json` | `DATA/audits/` |
| `COSMOLOGY/observatory/vector_validation_report.json` | `DATA/audits/` |
| `COSMOLOGY/stability/stability_report.json` | `DATA/stability/` |

Path resolution centralized in `DATA/paths.py`. Legacy paths are checked as fallback when reading.

### COSMOLOGY scientific model registry

`COSMOLOGY/models/` — `registry.json` + per-model `MODEL.md` files cataloging VSOP87B, Meeus Ch. 47, IAU 2000B/2006, and FD velocity. Implementation code remains in `ephemeris/`, `astronomy/`, `orientation/`.

### Calendar versioning foundation

`CALENDAR/models/calendar_v1.0/README.md` documents the policy: frozen historical calendar output, newer models for future projections only, `CosmicState` as common truth.

## What did not change

- All VSOP87B / lunar / orientation **math**
- Public Python APIs: `CosmicEngine`, `compute_state`, `VSOP87Backend`, Observatory runners
- Test count and behavior (57+ tests passing)
- `AstroApp/` contents

## Deliverables

- [x] Subsystem READMEs (`README.md`, `DATA/`, `CALENDAR/`, `DIVINATION/`, `COSMOLOGY/models/`)
- [x] Root repository map (`README.md`)
- [x] Migration notes (`PHASE8_MIGRATION.md`)
- [x] `tests/test_phase8_architecture.py`

## Regenerate manifests after fetch

```bash
python scripts/fetch_reference_data.py --validation-manifest
python scripts/generate_phase7_audit.py
```
