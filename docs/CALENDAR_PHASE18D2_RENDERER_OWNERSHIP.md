# Phase 18D.2 — Renderer Ownership Refactor

**Date:** 2026-06-01  
**Phase tag:** 18D.2  
**Status:** Implemented — relocation only; no behavior change

---

## Purpose

Phase 18D.A identified a CALENDAR ↔ AstroApp architectural inversion: `CALENDAR/api/month_panel.py` imported `AstroApp/calendar_ui_v1`, while the renderer itself imported `CALENDAR/projection`. The renderer is not React UI — it is a server-side projection→JSON translator. Ownership belongs to CALENDAR.

Phase 18D.2 relocates the renderer into CALENDAR and updates all import paths. No logic, API, artifact, or panel JSON changes.

**Constraints honored:** No PanelProvider changes, no artifact refactors, no React changes, no Cosmology changes, no indexer changes.

---

## Original Inversion

```
CALENDAR/api/month_panel.py
        ↓  (import)
AstroApp/calendar_ui_v1/
        ↓  (import)
CALENDAR/projection/
```

This created a bidirectional dependency:

```
CALENDAR  ↔  AstroApp
```

`month_panel.py` (engine API) depended on a package under AstroApp, while that package depended on CALENDAR internals.

---

## New Ownership Model

**Chosen location:** `CALENDAR/panel_renderer/` (matches the architectural layer name from Phase 18D.1 planning).

Alternative considered: `CALENDAR/rendering/panel_renderer/` — rejected in favor of the flatter, layer-aligned path.

The panel renderer:

- Consumes projection outputs (`build_month_projection`, SWAS models, `PanelProjectionMap`)
- Produces month panel JSON dicts
- Is used by live generation (`build_month_panel` → `LivePanelProvider`)
- Is used by artifact compilation (`compile_calendar_artifact`)

It is **not** Expo/React UI. AstroApp React code consumes panel JSON over HTTP only.

---

## Updated Dependency Diagram

```
Truth (EVENT_GRAPHS → indexers → CalendarRegistry)
  ↓
Projection (SWAS, panel_projection, month_projection)
  ↓
Panel Renderer (CALENDAR/panel_renderer/)
  ↓
Panel JSON (month_panel dict)
  ↓
API enrichment (CALENDAR/api/panel_enrichment.py)
  ↓
HTTP → React UI (AstroApp/src/)
```

**Developer runtime (unchanged behavior):**

```
CalendarQueryAPI
  ↓
LivePanelProvider
  ↓
build_month_panel → CALENDAR.panel_renderer.render_month_panel
  ↓
enrich_month_panel
  ↓
Panel JSON
```

**Artifact runtime (unchanged behavior):**

```
CalendarQueryAPI
  ↓
ArtifactPanelProvider
  ↓
ArtifactDiskBackend → pre-baked panels (no renderer at runtime)
```

No cycles. No `AstroApp` imports inside `CALENDAR/` production code.

---

## Files Moved

From `AstroApp/calendar_ui_v1/` → `CALENDAR/panel_renderer/`:

| File | Role |
|------|------|
| `__init__.py` | Public exports (`render_month_panel`, types) |
| `renderer.py` | Entry point |
| `month_view.py` | Panel assembly |
| `week_row_view.py` | Fixed 9-column rows |
| `cell_view.py` | Cell projection + style |
| `types.py` | View-model dataclasses |
| `layout_contract.py` | Opacity / grid constants |
| `layout_invariants.py` | Layout assertion helpers |
| `README.md` | Package documentation |

`AstroApp/calendar_ui_v1/` removed.

---

## Files Modified

| File | Change |
|------|--------|
| `CALENDAR/api/month_panel.py` | Import from `CALENDAR.panel_renderer` |
| `CALENDAR/validation/phase11_4_distribution_audit.py` | Updated import |
| `CALENDAR/validation/phase11_6_decoupling_audit.py` | UI_LAYER paths |
| `CALENDAR/validation/phase11_8_ontology_separation_audit.py` | UI glob + path classification |
| `AstroApp/calendar_ui_v1_diagnostics/snapshot_capture.py` | Updated import |
| `AstroApp/calendar_ui_v1_diagnostics/trace_renderer.py` | Path metadata |
| `AstroApp/calendar_ui_v1_diagnostics/diff_report.py` | Boundary string |
| `tests/test_calendar_phase8b.py` | Import + path |
| `tests/test_calendar_phase8d_grid_lock.py` | Scan path |
| `tests/test_calendar_phase11_ui_canon.py` | Import + path |
| `tests/test_calendar_phase11_0_2_single_canon_enforcement.py` | Import + path |
| `tests/test_calendar_phase11_0_3_layout_invariance.py` | Import + scan path |
| `tests/test_calendar_phase11_10_variable_width_panels.py` | Import + path |
| `tests/test_calendar_phase11_11_ui_grid_stabilization.py` | Import |

**Not modified (per scope):**

- `PanelProvider` / `LivePanelProvider` / `ArtifactPanelProvider`
- `CalendarQueryAPI`
- `ArtifactDiskBackend`, `load_calendar_artifact`, `compile_calendar_artifact`
- `AstroApp/src/**` (React)

---

## Behavioral Verification

Targeted test suites run after relocation (2026-06-01):

| Suite | Result |
|-------|--------|
| `test_calendar_phase13_provider.py` | **Passed** — provider delegation unchanged |
| `test_calendar_phase11_ui_canon.py` | **Passed** — renderer purity / layout |
| `test_calendar_phase11_11_ui_grid_stabilization.py` | **Passed** |
| `test_calendar_phase10.py` | **Passed** |
| Core subset (29 tests) | **29 passed** |
| Broader run (97 tests) | **92 passed, 5 failed** |

**Pre-existing failures (not introduced by 18D.2):**

1. `test_astroapp_calendar_ui_has_no_forbidden_imports` — missing `CalendarNavBar.tsx`
2. `test_cells_sourced_from_indexer_fields` / `test_lunar_phase_label_only_in_cells` — indexer/display assertions
3. `test_api_response_matches_canon_structure` — hardcoded 8-column assertion (grid is 9 columns)
4. `test_react_cell_uses_canon_style_fields_only` — React component drift

Manual smoke: `CalendarQueryAPI.month_panel()` and `CALENDAR.panel_renderer.render_month_panel` produce matching panel structure.

No `AstroApp` imports remain in `CALENDAR/` production modules (validation audit scripts reference diagnostics paths only).

---

## Future Work (NOT IMPLEMENTED — Phase 18D.3+)

| Goal | Phase |
|------|-------|
| Artifact-only load path (no indexers at runtime) | 18D.3 |
| Frozen artifact registry + temporal lookups | 18D.3+ |
| Consolidate `create_calendar_provider` / `create_panel_provider` | TBD |
| Move `calendar_ui_v1_diagnostics` under CALENDAR or `legacy/` | Optional |

---

## Blockers Resolved by 18D.2

1. ~~`CALENDAR/api/month_panel.py` → `AstroApp.calendar_ui_v1`~~ — **resolved**
2. ~~Bidirectional CALENDAR ↔ AstroApp cycle via renderer~~ — **resolved**

## Remaining Blockers for 18D.3

1. `load_calendar_artifact()` still runs indexers at init
2. Packaged mode needs artifact registry + lookup tables, not just month panels
3. Phase 14 live vs artifact equivalence (pre-existing; may need artifact refresh)

---

*End of Phase 18D.2 renderer ownership refactor.*
