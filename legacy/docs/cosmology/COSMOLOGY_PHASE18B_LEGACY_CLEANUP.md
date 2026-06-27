# Phase 18B — Legacy + Root Hygiene Cleanup

**Date:** 2026-06-01  
**Phase tag:** 18B

## Summary

Moved historical phase documentation, audit JSON, oracle-epoch Horizons snapshots, and stray root debug output into `legacy/`. Removed the Cosmology tab from AstroApp; Observatory is now the default route.

## Changes

| Area | Action |
|------|--------|
| `docs/PHASE*.md` (+ JSON) | → `legacy/docs/phase/` (49 files) |
| `docs/COSMOLOGY_PHASE*.md` | → `legacy/docs/cosmology/` (30 files) |
| `docs/CALENDAR_PHASE*.md` | → `legacy/docs/calendar/` (10 files) |
| `DATA/audits/` | → `legacy/data/audits/` (50 files); `paths.audits` updated |
| Oracle Horizons JSON | → `legacy/data/horizons/`; drift-validation path helpers added |
| Root `*.txt` scratch | → `legacy/scratch/` (10 files) |
| Cosmology tab UI | Archived to `legacy/ui/cosmology_tab/`; `/` → `/observatory` |
| Active `docs/` | 16 reference/handoff files retained |

## Not changed

- Engine, Calendar, AST dual-resolution, metadata fallbacks, polling
- CALENDAR ↔ COSMOLOGY relationships
- API field names or module symbols

See [`legacy/README.md`](../legacy/README.md).
