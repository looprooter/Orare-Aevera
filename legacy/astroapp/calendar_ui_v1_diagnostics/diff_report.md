# Phase 11.0.1 — UI Pipeline Drift Audit Report

Generated: 2026-06-07T16:19:28.485920+00:00
Test window: `zodiac_window_index=42`

> **Read-only diagnostic.** No calendar logic was modified.

## 1. Canonical integrity status

**PASS** — UI canon layer is the reference truth.

- Snapshot: `AstroApp\calendar_ui_v1_diagnostics\snapshots\canonical_snapshot.json`
- Rows: 5

## 2. API integrity status

**PASS** — Full `CalendarQueryAPI.month_panel` vs canonical grid.

- Snapshot: `AstroApp\calendar_ui_v1_diagnostics\snapshots\api_snapshot.json`
- Rows: 5

## 3. Drift classification

_No drift categories triggered._

### Per-layer comparison (canon baseline)

#### canon → enriched: **PASS**

_No structural drift detected._

#### canon → month_grid: **PASS**

_No structural drift detected._

#### canon → api: **PASS**

_No structural drift detected._

## 4. First divergence layer

**None detected** — structural grid identical from canon through API.

## 5. Clean vs corrupt boundary

- **Last layer where data is still pure:** `AstroApp/calendar_ui_v1/renderer.py (output of `render_month_panel`)`
- **First layer where interpretation begins:** `CALENDAR/API/panel_enrichment.py (adds solar-year labels only — structural grid unchanged per audit)`

### Pipeline map

| Order | Layer | Role |
|------:|-------|------|
| 1 | `CALENDAR_INDEXER` | Structure builder (upstream truth source) |
| 2 | `calendar_ui_v1.renderer` | UI canon — deterministic projection (CORRECT BY DEFINITION) |
| 3 | `panel_enrichment` | API header/cell metadata enrichment |
| 4 | `month_grid` | Delegates to canon + enrichment |
| 5 | `FastAPI /calendar/month` | HTTP transport — passes through CalendarQueryAPI.month_panel |
| 6 | `React CalendarMonthPanel` | Presentation — maps panel.lunar_weeks in order |

## 6. Root cause classification

**No drift detected** — pipeline preserves UI canon structure end-to-end

## 7. Layer trace summary

| Layer | Rows | Integrity | Drift from canon |
|-------|-----:|-----------|-----------------:|
| canon | 5 | PASS (baseline) | 0 |
| enriched | 5 | PASS | 0 |
| month_grid | 5 | PASS | 0 |
| api | 5 | PASS | 0 |

## 8. React static scan (CalendarMonthPanel.tsx)

_No forbidden recomposition patterns detected in React month panel._

## 9. Canon vs API — full finding list

_No structural drift detected._


---

Run: `python -m AstroApp.calendar_ui_v1_diagnostics.diff_report`
