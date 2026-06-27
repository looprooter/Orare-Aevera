# Architecture Lock — CALENDAR / COSMOLOGY / AstroApp

**Status:** Locked as of Phase 6.

## Pipeline (CALENDAR)

```
CYCLES
  → EVENT_RESOLVER (offline graph generation only)
  → EVENT_GRAPHS (immutable truth)
  → DYNAMIC_CYCLE_INDEXER (structure assignment)
  → CALENDAR_SYNTHESIZER (presentation projection)
  → CALENDAR_STATE (query output)
  → CALENDAR/API/CalendarQueryAPI (UI query surface)
```

## Presentation boundary

**`/AstroApp` is the only presentation layer.**

It may visualize CALENDAR and COSMOLOGY **independently**, but must **never merge their logic**.

| Layer | Authority | AstroApp access |
|-------|-----------|-----------------|
| **CALENDAR** | Graph-derived, deterministic | `CalendarQueryAPI` HTTP routes only |
| **COSMOLOGY** | Physics-derived, live | `/state`, `/validation/*` only |

**CALENDAR is graph-derived. COSMOLOGY is physics-derived. They do not interact semantically.**

## AstroApp rules

### Allowed

- Call `CalendarQueryAPI` (via `/calendar/*` HTTP)
- Read `CalendarState` / snapshot JSON from API
- Read indexed registry summaries from API
- Render snapshots and local UI state
- Navigation and render caching

### Forbidden in calendar UI

- Import or call `EVENT_RESOLVER`
- Import or call `COSMOLOGY` (including `compute_state`)
- Recompute timestamps or cycle boundaries
- Derive cycle logic independently in the client
- Create or mutate events
- Fallback to Gregorian month assumptions when graph data is missing

## Frozen subsystems

| Subsystem | Status |
|-----------|--------|
| `EVENT_GRAPHS/cosmology_v1/` | Frozen — do not regenerate without new cosmology version |
| `EVENT_RESOLVER` | Frozen — offline population only |
| `COSMOLOGY` production astronomy | Frozen |
| `calendar_v1.0` query semantics | Frozen |

## Two visual layers in AstroApp

1. **Cosmology Live View** (`index` tab) — real-time astronomical state via COSMOLOGY API. Unchanged by calendar work.

2. **Calendar Graph View** (`calendar` tab) — deterministic human-readable calendar from EVENT_GRAPHS via CalendarQueryAPI.

These are parallel, read-only views over separate authorities.
