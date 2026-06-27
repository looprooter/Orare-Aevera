# Phase 4 — Graph-Driven Calendar Validation Report

> **CYCLES define geometry. EVENT_RESOLVER discovers timestamps. EVENT_GRAPHS preserve truth. DYNAMIC_CYCLE_INDEXER assigns structure. Everything downstream may organize events, but nothing downstream may alter or invent them.**

## Summary

Phase 4 validates the graph-driven pipeline without regenerating EVENT_GRAPHS.

| Metric | Result |
|--------|--------|
| Total graph events | 2426 |
| Index time | 55.09 ms |
| Peak memory (index) | 650.4 KiB |
| Graph-only lookups (10000) | 1980.63 ms (0.1981 ms/lookup) |
| TemporalState lookups (10000) | 90590.03 ms (9.0590 ms/lookup) |

See [PHASE4_GRAPH_AUDIT.md](PHASE4_GRAPH_AUDIT.md) for per-graph residual metrics.

## Indexer object counts

| Structure | Count |
|-----------|-------|
| Lunar months | 457 |
| Solar years | 36 |
| Zodiac windows | 444 |
| Interval sets | 3 |

## Registry duration audit

### Lunar months
- Count: 457
- Shortest: 2529532.1 s (29.28 days)
- Longest: 2576881.8 s (29.83 days)
- Average: 2551520.8 s (29.53 days)

### Solar years
- Count: 36
- Shortest: 31556948.6 s (365.24 days)
- Longest: 31558547.4 s (365.26 days)
- Average: 31557828.3 s (365.25 days)

### Zodiac windows
- Count: 444
- Shortest: 2542977.1 s (29.43 days)
- Longest: 2717543.3 s (31.45 days)
- Average: 2629829.6 s (30.44 days)

## Architectural validation

### Requirement 1 — No EVENT_RESOLVER during graph-backed operation

| Operation | EVENT_RESOLVER | Notes |
|-----------|----------------|-------|
| `DynamicCycleIndexer.index()` | Not used | Graph read only |
| `CalendarProjector.project()` | Not used | Registry presentation |
| `graph_lookup_snapshot()` | Not used | Pure graph/registry |
| `CalendarV1Builder.build_cache()` | Not used | Index + project only |
| `CalendarV1Builder.temporal_state_at()` | Not used | **One COSMOLOGY `compute_state` call per query for display longitudes** (sun sign from longitude, elongation metadata). Calendar labels (season, phase, year index) are graph-driven. |

### Requirement 2 — Indexer purity

Enforced by `tests/test_calendar_phase2.py` and `tests/test_calendar_phase4.py` (zero COSMOLOGY imports).

### Requirement 3 — Synthesizer presentation only

`CalendarProjector` maps `DynamicCycleRegistry` → `CalendarStructure` with no grouping logic.

## Coverage validation

- Interval partitions: no gaps/overlaps within each cycle graph span
- Lunar months span first → last new moon in graph
- Solar years span first → last vernal equinox in graph
- Zodiac windows span first → last ingress in graph
- Registry introduces no timestamps absent from graphs

## Edge cases

1. **Pre-first-event period** (Mayan Epoch → first graph event): `solar_year_index`, lunar month, and zodiac window lookups return `None` — expected; Epoch Segment not modeled (Phase 5).
2. **Post-last-event period** (after last solved event before 2050): same — no extrapolation beyond graph ledger.
3. **`temporal_state_at` active_solar_sign** uses live COSMOLOGY longitude, not zodiac ingress graph — documented exception for display.

## Remaining debt

1. Graph-only `active_solar_sign` from `zodiac_windows` (eliminate display COSMOLOGY call).
2. Epoch Segment labeling.
3. Lazy loading for large lunar graph in application queries.

## Recommendations before Phase 5

1. Application integration using `load_graph` + `build_cache` only (no resolver in query path).
2. Expose graph-only lookup API for UI (`graph_lookup_snapshot`).
3. Optional mmap/lazy event loading for `lunar_phase.json`.
4. Wire AstroApp to prebuilt `CalendarCache` from EVENT_GRAPHS.
