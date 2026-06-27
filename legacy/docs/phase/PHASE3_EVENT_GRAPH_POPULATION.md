# Phase 3 — EVENT_GRAPHS Population & Validation

**Date:** 2026-06-06  
**Horizon:** Mayan Epoch (`t = 0`) → 2050-01-01 00:00:00 UTC  
**Cosmology version:** `cosmology_v1`

> **CYCLES define geometry. EVENT_RESOLVER discovers timestamps. EVENT_GRAPHS preserve truth. DYNAMIC_CYCLE_INDEXER assigns structure. Everything downstream may organize events, but nothing downstream may alter or invent them.**

---

## Architecture

```
CYCLES
    ↓
EVENT_RESOLVER
    ↓
EVENT_GRAPHS
    ↓
DYNAMIC_CYCLE_INDEXER
    ↓
CALENDAR_SYNTHESIZER
    ↓
CALENDAR_STATE
```

---

## Horizon

| Field | Value |
|-------|-------|
| `t_start_mayan_atomic_s` | `0.0` (Mayan Epoch) |
| `t_end_mayan_atomic_s` | `1168519703.0` |
| UTC audit reference (end) | `2050-01-01T00:00:00+00:00` |

Internal time is Mayan atomic seconds. UTC appears only in `generated_at_utc_audit` metadata.

---

## Cycles generated

| Cycle | Events | File |
|-------|--------|------|
| `solar_zodiac` | **445** | `CALENDAR/EVENT_GRAPHS/cosmology_v1/solar_zodiac.json` |
| `seasonal` | **149** | `CALENDAR/EVENT_GRAPHS/cosmology_v1/seasonal.json` |
| `lunar_phase` | **1832** | `CALENDAR/EVENT_GRAPHS/cosmology_v1/lunar_phase.json` |

**Deferred:** retrograde, planetary aspects (not populated).

Registry: `CALENDAR/EVENT_GRAPHS/cosmology_v1/registry.json` — references the three primary graphs only.

---

## Generation procedure

1. Script: `scripts/generate_event_graphs.py`
2. Module: `CALENDAR/EVENT_GRAPHS/generator.py`

### Protocol

For each primary cycle:

1. Load static boundaries from `CYCLES`.
2. Find first event via `solve_next_event` across all boundaries (chronological minimum).
3. For each subsequent event, call `solve_next_event(cycle_id, boundary_id, t_after)` for the **next boundary in static declaration order** (cyclic).
4. Advance: `t_after = event.mayan_atomic_s + 1.0` only.
5. Stop when next event would exceed horizon end.
6. Write complete graph atomically (`.json.tmp` → validate → rename).
7. Update registry.

**No** interpolation, mean periods, scanning grids, or synthetic timestamps.

### Runtime

Full horizon generation ~11–12 minutes on reference hardware (dominated by `lunar_phase`).

---

## Validation procedure

Module: `CALENDAR/EVENT_GRAPHS/validate.py`

Per graph:

| Check | Rule |
|-------|------|
| Schema | Required fields per EVENT_GRAPHS spec |
| Ordering | Strictly increasing `mayan_atomic_s` |
| Residuals | `\|residual_error\| ≤ 0.01°` |
| Boundaries | `boundary_id` ∈ cycle static definitions |
| Horizon | All events ∈ `[0, 1168519703.0]` |
| Cyclic sequence | Zodiac / seasonal / lunar phase order maintained |

### Cycle-specific

- **Solar zodiac:** 12 ingresses repeat in sign order (phase-aligned from first event).
- **Seasonal:** VE → SS → AE → WS repeated.
- **Lunar:** NM → FQ → FM → LQ repeated; NM→NM interval ≥ 25 days (sanity only).

Tests: `tests/test_event_graphs_phase3.py`

---

## Files added

| Path | Purpose |
|------|---------|
| `CALENDAR/EVENT_GRAPHS/horizon.py` | Horizon constants |
| `CALENDAR/EVENT_GRAPHS/generator.py` | Graph generation |
| `CALENDAR/EVENT_GRAPHS/validate.py` | Graph validation |
| `scripts/generate_event_graphs.py` | CLI entry point |
| `CALENDAR/EVENT_GRAPHS/cosmology_v1/solar_zodiac.json` | Populated ledger |
| `CALENDAR/EVENT_GRAPHS/cosmology_v1/seasonal.json` | Populated ledger |
| `CALENDAR/EVENT_GRAPHS/cosmology_v1/lunar_phase.json` | Populated ledger |
| `tests/test_event_graphs_phase3.py` | Integrity tests |
| `docs/PHASE3_EVENT_GRAPH_POPULATION.md` | This document |

---

## Known limitations

1. **First-event discovery** scans all static boundaries once per cycle (orchestration only).
2. **Subsequent events** follow cyclic static order — valid for monotonic primary cycles; retrograde would need different orchestration when populated.
3. **Epoch Segment** (Mayan Epoch → first VE) not separately labeled in graphs (see `docs/YEAR_ZERO.md`).
4. **Graph size:** `lunar_phase.json` is large (~1832 events); consider compression for distribution if needed.
5. **Regeneration** requires full recompute — no partial append.

---

## Anomalies

None blocking. All three graphs passed validation on first successful generation run after cyclic-orchestration optimization.

---

## Recommendations before Phase 4 (Indexer Stress Testing)

1. Load full graphs in `DynamicCycleIndexer` and benchmark index time / memory.
2. Stress-test `CalendarV1Builder.temporal_state_at` at random timestamps across horizon.
3. Verify Year 0 / Epoch Segment labeling when indexer gains `EpochSegmentInstance`.
4. Add CI job: regenerate graphs on cosmology/resolver version bump only (not every commit).
5. Consider read-only mmap / lazy loading for large lunar graph in UI horizon queries.
