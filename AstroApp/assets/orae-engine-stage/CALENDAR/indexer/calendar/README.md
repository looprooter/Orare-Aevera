# CALENDAR_INDEXER

**Status:** Phase 9 foundation — calendar-specific structure assignment.

## Responsibility

`CALENDAR_INDEXER` consumes:

1. **`DynamicCycleRegistry`** from `DYNAMIC_CYCLE_INDEXER` (astronomical cycle instances, event intervals, graph-backed windows)
2. **`CalendarSpecification`** from `CALENDAR_SPECIFIER` (rules, no timestamps)

It produces:

- `CalendarRegistry` — calendar-specific indexed structures
- `CalendarDayInstance` — authoritative day ordinals, lunar-week grid fields
- `LunarWeekInstance` (optional explicit rows)

## Pipeline position

```
EVENT_GRAPHS
  ↓
DYNAMIC_CYCLE_INDEXER     ← astronomical only
  ↓
CALENDAR_SPECIFIER        ← rules (parallel)
  ↓
CALENDAR_INDEXER          ← this package
  ↓
CALENDAR_SYNTHESIZER
```

## Phase 9 scope

This phase creates the package, target schemas, and audit documentation.

**Not in scope:**

- Rewiring `CalendarV1Builder`
- Moving `build_zodiac_days` / `assign_lunar_week_structure` out of `DYNAMIC_CYCLE_INDEXER`
- Changing runtime calendar output

`CalendarIndexer.index()` returns an empty `CalendarRegistry` shell until migration.

## Planned migration (from Phase 8E / Phase 9 audit)

| Current location | Target location |
|------------------|-----------------|
| `build_zodiac_days` | `CALENDAR_INDEXER` |
| `assign_lunar_week_structure` | `CALENDAR_INDEXER` |
| `ZodiacDayInstance` calendar fields | `CalendarDayInstance` |
| `build_epoch_segment`, `build_solar_years` | **Debatable** — may remain dynamic or move to calendar indexer |
| `panel_membership`, overflow flags | `CALENDAR_SYNTHESIZER` (PanelView) |

## Must not

- Call COSMOLOGY or EVENT_RESOLVER
- Alter EVENT_GRAPH timestamps
- Invent rules (must read `CALENDAR_SPECIFIER`)
