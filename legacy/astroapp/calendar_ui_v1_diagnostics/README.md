# calendar_ui_v1_diagnostics — Phase 11.0.1

Read-only diagnostic layer for UI pipeline isolation and drift audit.

## Purpose

This module exists to identify **where deterministic calendrical structure becomes non-deterministic** during rendering.

It assumes **`calendar_ui_v1` is correct by definition**. Any downstream mismatch is treated as corruption until proven otherwise.

## Pipeline traced

```
CALENDAR_INDEXER
   ↓
calendar_ui_v1.renderer
   ↓
panel_enrichment (API layer)
   ↓
month_panel / CalendarQueryAPI
   ↓
FastAPI /calendar/month
   ↓
React CalendarMonthPanel
```

## Modules

| File | Role |
|------|------|
| `snapshot_capture.py` | Writes `canonical_snapshot.json` and `api_snapshot.json` |
| `compare_pipeline.py` | Structural diff (rows, columns, padding, overflow flags) |
| `trace_renderer.py` | Layer-by-layer integrity trace |
| `diff_report.py` | Generates `diff_report.md` |

## Usage

From repository root:

```bash
python -m AstroApp.calendar_ui_v1_diagnostics.diff_report
```

Outputs:

- `snapshots/canonical_snapshot.json`
- `snapshots/api_snapshot.json`
- `snapshots/pipeline_layers.json`
- `diff_report.md`

## Constraints

This diagnostic layer **must not**:

- Modify calendar logic, indexer, specifier, alignment, or UI canon renderer
- Fix layout issues or reshape data
- Compare styling, headers, or formatting (structure only)

## Default test window

`zodiac_window_index=42` (stable panel used in regression tests)
