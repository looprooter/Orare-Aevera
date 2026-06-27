# Calendar Day Definition

**Status:** Authoritative policy for `calendar_v1.0` indexing (Phase 8B).

## Summary

A **calendar day** is a fixed **86 400 Mayan atomic seconds** (`CALENDAR_DAY_SECONDS`) anchored to the start of a zodiac window (solar ingress). Day ordinals (`1`, `2`, … `N`) are assigned sequentially by **DYNAMIC_CYCLE_INDEXER** and are not recomputed downstream.

## Time base

| Concept | Policy |
|---------|--------|
| Calendar indexing | **Mayan atomic time** (`mayan_atomic_s`) only |
| Day length | `86400.0` atomic seconds (SI day) |
| Zodiac month start | `ZodiacWindowInstance.start.mayan_atomic_s` (ingress event) |
| Day 1 | `[window.start, window.start + 86400)` |
| Day N | Last half-open interval before `window.end` |

Calendar days are **half-open** intervals: `[start, end)`.

## What calendar days are not

- **Not UTC civil midnights.** No conversion to UTC for indexing or ordinal assignment.
- **Not Gregorian calendar days.** The UI does not align months to Monday–Sunday or civil month boundaries.
- **Not leap-second-adjusted days.** Leap seconds exist only in UTC display/conversion utilities (e.g. when formatting instants for human readers). They do **not** change `CALENDAR_DAY_SECONDS`, day boundaries, or ordinals.

## Authority chain

```
EVENT_GRAPHS (solar_zodiac ingress timestamps)
  → CALENDAR_SPECIFIER (calendar_v1-0-0 Rule 7 — CALENDAR_DAY_SECONDS)
  → CALENDAR_INDEXER (target) / DYNAMIC_CYCLE_INDEXER (legacy path)
      → ZodiacDayInstance.day_ordinal  (authoritative)
  → DynamicCycleRegistry.zodiac_days
  → CalendarQueryAPI / month_grid (layout only — lookup ordinals, do not invent)
  → AstroApp (display only)
```

Policy definitions: `CALENDAR/CALENDAR_SPECIFIER/README.md`.

## Ordinal rules

1. `day_ordinal` starts at **1** for each zodiac window (never 0).
2. Ordinals are **contiguous integers** with no skips and no duplicates within a window.
3. Ordinals are assigned by **loop index** during partitioning, not by `floor((t - t0) / 86400)`.
4. The final day may be shorter than 86400 seconds (partial tail before next ingress).

## Downstream responsibilities

| Layer | May do | May not do |
|-------|--------|------------|
| DYNAMIC_CYCLE_INDEXER | Partition windows into `ZodiacDayInstance` records | — |
| CALENDAR/API (`month_grid`) | Group days into lunar-week rows; overflow styling | Invent day numbers; bucket arithmetic on timestamps |
| AstroApp | Render `day_index` from API | Recompute ordinals |

## Implementation reference

- Constant: `CALENDAR_DAY_SECONDS = 86400.0` in `CALENDAR/DYNAMIC_CYCLE_INDEXER/indexer.py`
- Type: `ZodiacDayInstance` in `CALENDAR/DYNAMIC_CYCLE_INDEXER/instances.py`
- Builder: `build_zodiac_days()` in `CALENDAR/DYNAMIC_CYCLE_INDEXER/indexer.py`

## Leap seconds and UTC (display only)

When AstroApp or other tools show wall-clock times:

- Mayan atomic instants may be converted to UTC for display.
- Leap-second tables may affect **displayed** UTC labels.
- Such conversions **must not** feed back into calendar day indexing, month panels, or ordinal assignment.

Calendar truth remains purely atomic.
