# Phase 18A.1 — Project Nomenclature Cleanup (Oracle → Aevara)

**Date:** 2026-06-20  
**Phase tag:** 18A.1  
**Canonical project name:** Aevara  
**Subsystem terminology:** The Aevaran Engine · The Aevaran Calendar · The Aevaran Time System

---

## Summary

Semantic and documentation cleanup only. No engine math, API serialization keys, or calendar mathematics were changed.

---

## Active files modified

| Area | Files |
|------|--------|
| Metadata | `COSMOLOGY/metadata/field_registry.py` |
| Fallback metadata | `AstroApp/src/lib/observatoryTemporalMetadata.ts` |
| Presentation comments | `AstroApp/src/lib/observatoryAstTime.ts`, `COSMOLOGY/output/view_model/ast_oracle_time.py` |
| UI | `AstroApp/src/app/observatory.tsx` (phase subtitle) |
| Calendar | `CALENDAR/swas_reconciler/lunar_week_assignment.py` (docstring) |
| Paths | `DATA/paths.py` (comment) |
| Scripts | `scripts/fetch_horizons_snapshot.py` (comment) |
| Tests (descriptions only) | `tests/test_calendar_swas_v*.py`, `tests/test_phase12_1_elp_audit.py` |
| Active docs | `README.md`, `AstroApp/README.md`, `COSMOLOGY/README.md`, `pyproject.toml` |
| Architecture docs | `docs/FRAME_SYSTEMS.md`, `docs/COSMOLOGY_LIMITATIONS.md`, `docs/TIME_MODEL_AUDIT.md`, `docs/CALENDAR_HANDOFF_PROMPT.md` |

---

## Historical files intentionally skipped

- `docs/PHASE*.md` — phase reports and release archives  
- `docs/COSMOLOGY_PHASE17*.md` and other timestamped audits  
- `DATA/audits/*.json` — frozen audit snapshots  
- `DATA/horizons/**/horizons_oracle_epoch.json`, `oracle_epoch.json` — frozen reference filenames  
- `COSMOLOGY/observatory/elp_*.py` — internal audit JSON keys (`oracle_stage_*`, `oracle_production_*`) tied to historical artifacts  
- `.venv/` — third-party packages  

---

## Remaining occurrences (justified)

| Pattern | Location | Justification |
|---------|----------|---------------|
| `Oracle_LLM` | README, paths, handoff | **Disk folder name** on disk — not product branding |
| `ast_oracle_time` | field registry, API, UI | **Frozen serialization / API field id** — UI text uses Aevaran |
| `ast_oracle_calendar` | view model, tests | **Frozen serialization key** |
| `AstOracleCalendar`, `parseAstOracleCalendar` | TS/Python symbols | **Internal identifiers** tied to frozen keys; no user-visible “Oracle” |
| `astOracleTime` | TS constant mapping to field id | Internal key alias |
| `oracle_epoch` | `epochs.py`, drift refs, DATA | **Frozen epoch id** and Horizons artifact compatibility |
| `horizons_oracle_epoch.json` | DATA paths | **Frozen filename** |
| `oracle-llm` | `pyproject.toml` package name | **Poetry distribution id** — not user-facing |
| `AstOracleCalendar` class | `ast_oracle_time.py` | Internal type name; module path unchanged per non-goals |
| Historical “Oracle Epoch” | `docs/TIME_MODEL_AUDIT.md` | Documented **legacy term** mapping to Mayan Epoch |
| `Oracle` | `docs/PHASE*.md`, DATA audits | **Historical archives** — intentionally preserved |

---

## Vocabulary applied

| Former (active UI/docs) | Current |
|-------------------------|---------|
| Oracle calendar date / system | Aevaran calendar date / system |
| Oracle Calendar Time | Aevaran Calendar Time |
| Oracle engine / project | The Aevaran Engine / Aevara |
| Oracle Epoch (docs) | Mayan Epoch |
| Oracle Time | Aevaran Time (via AST metadata) |

---

## Verification

- Phase 17 metadata and astrology tests: **pass**
- No changes to `COSMOLOGY/core/`, `DerivedMetrics`, `CosmicEngine`, or CALENDAR math
- Developer platform `eclipse_screening` unchanged

---

## Goal status

**Zero active user-facing uses of “Oracle”** outside justified frozen identifiers and disk-path references. Historical phase and audit archives retain original terminology.
