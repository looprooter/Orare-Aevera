# panel_renderer — Panel Canon Layer (Phase 11 / 18D.2)

This package is a **deterministic renderer** of `CALENDAR_INDEXER` output. It performs **zero calendrical computation**.

Relocated from `AstroApp/calendar_ui_v1` in Phase 18D.2 — ownership belongs to CALENDAR, not AstroApp.

## Principle

The panel renderer is not a calendar system. It is a projector of precomputed structure.

If a value is missing, ambiguous, or unclear, it is rendered as-is or blank — never inferred.

## Allowed inputs

- `CalendarRegistry`
- `CalendarDayInstance`
- `LunarWeekInstance` (row ordering when present)
- `panel_membership` (via indexer lookup helpers — filter only)
- Precomputed fields on day instances:
  - `lunar_week_index`, `lunar_week_day_index`
  - `lunar_phase_label`
  - `is_overflow_prev`, `is_overflow_next`
  - `day_ordinal`, `zodiac_window_index`, `zodiac_sign`

## Forbidden

- `EVENT_GRAPHS`, `DYNAMIC_CYCLE_INDEXER`
- `CALENDAR_SPECIFIER`, `ALIGNMENT_SPECIFIER`
- Time arithmetic (86400, midpoints, ingress logic)
- Row/column construction beyond indexer indices
- Phase or overflow inference
- Sorting rows by timestamp
- Splitting or merging lunar weeks

## Layout contract (Phase 11.0.3)

- **Rule A:** Every row renders exactly 9 cells; missing slots are explicit `is_padding` cells.
- **Rule B:** `style.opacity` = 1.0 when `zodiac_window_index === panel zodiac_window_index`, else 0.35. No in_month or overflow-based opacity.
- **Rule E:** No row normalization after indexer output — see `layout_invariants.py`.

## Usage

```python
from CALENDAR.panel_renderer import render_month_panel

panel = render_month_panel(calendar_registry, zodiac_window_index=42)
```

Header labels that require astronomical context (e.g. solar year index) are enriched outside this layer by the API adapter — not computed here.

## Modules

| Module | Role |
|--------|------|
| `renderer.py` | Entry point |
| `month_view.py` | Panel assembly |
| `week_row_view.py` | Fixed 9-column rows |
| `cell_view.py` | Cell projection + style hints |
| `types.py` | View-model types |
