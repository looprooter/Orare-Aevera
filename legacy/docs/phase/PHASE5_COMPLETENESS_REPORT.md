# Phase 5 — Calendar Completeness Report

**Date:** 2026-06-01  
**Scope:** Epoch segment modeling, graph-authoritative TemporalState, freeze readiness for `calendar_v1.0`

---

## Executive Summary

Phase 5 completes the architectural work required before `calendar_v1` freeze. All calendar label semantics on the query path now derive from **EVENT_GRAPHS → DYNAMIC_CYCLE_INDEXER → CALENDAR_SYNTHESIZER → CALENDAR_STATE** without live astronomy.

**Verdict:** `calendar_v1.0` is architecturally complete for calendar label queries. No blockers remain for freeze declaration on the query/lookup path.

---

## Architecture Review

The enforced pipeline remains:

```
CYCLES
  → EVENT_RESOLVER
  → EVENT_GRAPHS
  → DYNAMIC_CYCLE_INDEXER
  → CALENDAR_SYNTHESIZER
  → CALENDAR_STATE
```

| Layer | Role | Phase 5 status |
|-------|------|----------------|
| CYCLES | Geometry definitions | Unchanged (frozen) |
| EVENT_RESOLVER | Timestamp discovery | Unchanged (frozen) |
| EVENT_GRAPHS | Preserved truth | Unchanged (not regenerated) |
| DYNAMIC_CYCLE_INDEXER | Structure assignment | **+ EpochSegmentInstance, graph lookups** |
| CALENDAR_SYNTHESIZER | Presentation projection | Unchanged |
| CALENDAR_STATE | Query output | **+ graph_position (graph-only TemporalPosition)** |

Foundational rule preserved: **downstream organizes events; it does not alter or invent them.**

---

## Phase 5 Deliverables

### 5A — Epoch Segment

- Added `EpochSegmentInstance` (`start_mayan_atomic_s`, `end_mayan_atomic_s`, `end` event).
- `DynamicCycleRegistry.epoch_segment` populated by `build_epoch_segment()` from seasonal graph.
- Interval `[0, first_vernal_equinox)` is explicitly indexed.
- Lookup helpers: `epoch_segment_at`, `solar_year_or_epoch_at`, `calendar_solar_year_index_at`.
- Calendar Year 0 = epoch segment; Year 1+ = `SolarYearInstance.cycle_index + 1`.

### 5B — Graph-Driven Solar Sign

- `CalendarV1Builder.temporal_state_at()` no longer calls `compute_state()`.
- `active_solar_sign` derives from `ZodiacWindowInstance.sign` via `zodiac_window_at()`.
- Path: `mayan_atomic_s → ZodiacWindowInstance → sign`.

### 5C — TemporalState Authority Audit

Calendar concepts verified graph-only on query path:

| Concept | Source |
|---------|--------|
| Solar year index | `calendar_solar_year_index_at` (0 = epoch, 1+ = solar years) |
| Lunar month index | `lunar_month_index_at` |
| Season | `season_label_at` on seasonal graph |
| Lunar phase label | `phase_label_at` on lunar graph |
| Solar sign | `ZodiacWindowInstance.sign` |
| Zodiac window | `zodiac_window_at` |

Tests (`tests/test_calendar_phase5.py`) patch `COSMOLOGY.compute_state` and `EventResolver.solve_next_event` and assert neither is invoked during `temporal_state_at()`.

### 5D — Freeze Preparation

This document.

---

## Authority Review

### COSMOLOGY

| Path | COSMOLOGY usage |
|------|-----------------|
| `CalendarV1Builder.temporal_state_at()` | **None** |
| `graph_lookup_snapshot()` | **None** |
| `DYNAMIC_CYCLE_INDEXER` | **None** (import scan enforced) |
| `CalendarV1Builder.build_cache()` / `load_cache_from_graphs()` | **None** |
| `CalendarV1Builder.resolve_events()` / `load_or_resolve()` | Uses resolver → `compute_state` (graph **generation** only, not query) |

COSMOLOGY remains required only for **initial graph population** and resolver-backed regeneration — not for calendar label queries against populated graphs.

### EVENT_RESOLVER

| Path | Resolver usage |
|------|----------------|
| Calendar label queries | **None** |
| Graph load + index + synthesize | **None** |
| `load_or_resolve()` when cache miss | Uses resolver (offline generation path) |

---

## Graph Authority Review

All calendar semantics on the query path derive from:

1. **EVENT_GRAPHS** — boundary events and metadata labels  
2. **DYNAMIC_CYCLE_INDEXER** — epoch segment, solar years, lunar months, zodiac windows  
3. **CALENDAR_SYNTHESIZER** — structure projection (no new timestamps)  
4. **CALENDAR_STATE** — `temporal_position_from_cache()` assembles `TemporalPosition`

Horizon anchor `t = 0` for epoch segment start is the documented Mayan Epoch (horizon metadata), not a solver-invented event. Timestamp authority validation exempts this anchor explicitly.

---

## Metrics (post–Phase 5)

| Metric | Value |
|--------|-------|
| Graph events | 2426 |
| Index time | ~55 ms |
| Peak index memory | ~651 KiB |
| Graph lookup (10k avg) | ~0.19 ms |
| TemporalState (10k avg) | **~0.19 ms** (was ~9 ms with COSMOLOGY) |
| Epoch segment | Present |
| Solar years | 36 |
| Zodiac windows | 444 |
| Tests | **171 passed** |

---

## Remaining Debt (non-blocking for freeze)

These items do **not** block `calendar_v1` freeze for graph-driven calendar queries:

1. **Graph generation path** — `CalendarV1Builder.resolve_events()` / `load_or_resolve()` still uses EVENT_RESOLVER + COSMOLOGY when graphs are missing or being extended. This is offline population, not runtime calendar semantics.

2. **Metadata fields** — `TemporalPosition.cosmology_version` records which graph bundle was indexed; it is not a live COSMOLOGY call.

3. **Horizon tail** — Timestamps after the last indexed solar year end remain outside epoch/solar-year coverage (same as Phase 4; graph horizon extends beyond last VE interval).

4. **Higher layers** — UI, API, and integration layers may still call COSMOLOGY independently for non-calendar astronomy display; that is outside `calendar_v1` scope.

---

## Constraints Verified

| Constraint | Status |
|------------|--------|
| EVENT_GRAPHS not regenerated | ✓ |
| COSMOLOGY not modified | ✓ |
| EVENT_RESOLVER not modified | ✓ |
| No new calendar concepts | ✓ |
| No architecture redesign | ✓ |
| No retrogrades / aspects | ✓ |

---

## Success Criteria

| Criterion | Status |
|-----------|--------|
| Epoch Segment exists and is indexed | ✓ |
| Year 0 ambiguity eliminated | ✓ |
| `active_solar_sign` from zodiac windows | ✓ |
| TemporalState calendar semantics graph-only | ✓ |
| No live astronomy for calendar labels | ✓ |
| EVENT_GRAPHS remain authoritative | ✓ |
| Final completeness audit produced | ✓ |

---

## Freeze Recommendation

**`calendar_v1.0` is ready to be declared frozen** for graph-driven calendar label queries over the populated `cosmology_v1` horizon.

Freeze declaration means:

- Query semantics are fixed and graph-authoritative.
- EVENT_GRAPHS for `cosmology_v1` are the source of truth.
- COSMOLOGY and EVENT_RESOLVER changes do not affect calendar label output unless graphs are deliberately regenerated in a future cosmology version.

---

## Files Changed (Phase 5)

| Area | Files |
|------|-------|
| Indexer | `DYNAMIC_CYCLE_INDEXER/instances.py`, `indexer.py`, `lookup.py`, `__init__.py` |
| State | `CALENDAR_STATE/graph_position.py` |
| Builder | `CALENDAR_MODELS/calendar_v1/builder.py` |
| Validation | `validation/coverage.py`, `validation/__init__.py` (removed `validation/lookup.py`) |
| Tests | `tests/test_calendar_phase5.py`, `tests/test_calendar_phase4.py` |
| Docs | `docs/YEAR_ZERO.md`, this report |
