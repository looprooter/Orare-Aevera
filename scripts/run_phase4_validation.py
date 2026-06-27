#!/usr/bin/env python3
"""Phase 4 validation — benchmarks and audit report generation."""

from __future__ import annotations

import sys
import time
import tracemalloc
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from CALENDAR.models.calendar_live.builder import CalendarV1Builder
from CALENDAR.indexer.dynamic import DynamicCycleIndexer
from CALENDAR.events.graphs.horizon import (
    HORIZON_END_MAYAN_ATOMIC_S,
    HORIZON_START_MAYAN_ATOMIC_S,
    PRIMARY_GRAPH_CYCLES,
)
from CALENDAR.events.graphs.storage import graphs_package_root, read_event_graph
from CALENDAR.validation.audit import audit_graph, audit_registry
from CALENDAR.validation.coverage import validate_registry_coverage, validate_registry_timestamp_authority
from CALENDAR.indexer.dynamic import graph_lookup_snapshot

SAMPLE_SIZE = 10_000


def load_graphs():
    base = graphs_package_root()
    return {cid: read_event_graph(cid, base=base) for cid in PRIMARY_GRAPH_CYCLES}


def main() -> int:
    graphs = load_graphs()
    total_events = sum(len(v) for v in graphs.values())

    tracemalloc.start()
    t0 = time.perf_counter()
    registry = DynamicCycleIndexer().index(graphs)
    index_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    validate_registry_coverage(registry, graphs)
    validate_registry_timestamp_authority(registry, graphs)

    builder = CalendarV1Builder()
    cache = builder.build_cache(graphs)

    t1 = time.perf_counter()
    for i in range(SAMPLE_SIZE):
        t = HORIZON_START_MAYAN_ATOMIC_S + (
            (HORIZON_END_MAYAN_ATOMIC_S - HORIZON_START_MAYAN_ATOMIC_S)
            * (i + 0.5)
            / SAMPLE_SIZE
        )
        graph_lookup_snapshot(registry, graphs, t)
    lookup_ms = (time.perf_counter() - t1) * 1000.0

    t2 = time.perf_counter()
    for i in range(SAMPLE_SIZE):
        t = HORIZON_START_MAYAN_ATOMIC_S + (
            (HORIZON_END_MAYAN_ATOMIC_S - HORIZON_START_MAYAN_ATOMIC_S)
            * (i + 0.5)
            / SAMPLE_SIZE
        )
        builder.temporal_state_at(cache, t)
    state_ms = (time.perf_counter() - t2) * 1000.0

    graph_audits = [audit_graph(cid) for cid in PRIMARY_GRAPH_CYCLES]
    reg_audit = audit_registry(registry)

    graph_audit_md = _render_graph_audit(graph_audits)
    validation_md = _render_validation_report(
        index_ms=index_ms,
        peak_bytes=peak_bytes,
        total_events=total_events,
        registry=registry,
        reg_audit=reg_audit,
        lookup_ms=lookup_ms,
        state_ms=state_ms,
        sample_size=SAMPLE_SIZE,
    )

    (REPO / "docs" / "PHASE4_GRAPH_AUDIT.md").write_text(graph_audit_md, encoding="utf-8")
    (REPO / "docs" / "PHASE4_VALIDATION_REPORT.md").write_text(validation_md, encoding="utf-8")

    print(f"Index: {index_ms:.1f} ms, peak memory {peak_bytes / 1024:.1f} KiB")
    print(f"Graph lookups ({SAMPLE_SIZE}): {lookup_ms:.1f} ms")
    print(f"TemporalState ({SAMPLE_SIZE}, includes COSMOLOGY display): {state_ms:.1f} ms")
    print("Wrote docs/PHASE4_GRAPH_AUDIT.md and docs/PHASE4_VALIDATION_REPORT.md")
    return 0


def _render_graph_audit(records) -> str:
    lines = [
        "# Phase 4 — Graph Audit Metrics",
        "",
        "> CYCLES define geometry. EVENT_RESOLVER discovers timestamps. "
        "EVENT_GRAPHS preserve truth. DYNAMIC_CYCLE_INDEXER assigns structure. "
        "Everything downstream may organize events, but nothing downstream may alter or invent them.",
        "",
        "| Cycle | Events | Horizon start | Horizon end | Avg |residual| | Max |residual| | Min |residual| | Worst event |",
        "|-------|--------|---------------|-------------|----------------|----------------|----------------|-------------|",
    ]
    for r in records:
        lines.append(
            f"| {r.cycle_id} | {r.event_count} | {r.horizon_start:.0f} | {r.horizon_end:.0f} | "
            f"{r.avg_residual_error:.2e} | {r.max_residual_error:.2e} | {r.min_residual_error:.2e} | "
            f"{r.worst_event_boundary_id} @ {r.worst_event_mayan_atomic_s:.3f} |"
        )
    lines.append("")
    return "\n".join(lines)


def _render_validation_report(**kw) -> str:
    r = kw["reg_audit"]
    reg = kw["registry"]
    return f"""# Phase 4 — Graph-Driven Calendar Validation Report

> **CYCLES define geometry. EVENT_RESOLVER discovers timestamps. EVENT_GRAPHS preserve truth. DYNAMIC_CYCLE_INDEXER assigns structure. Everything downstream may organize events, but nothing downstream may alter or invent them.**

## Summary

Phase 4 validates the graph-driven pipeline without regenerating EVENT_GRAPHS.

| Metric | Result |
|--------|--------|
| Total graph events | {kw['total_events']} |
| Index time | {kw['index_ms']:.2f} ms |
| Peak memory (index) | {kw['peak_bytes'] / 1024:.1f} KiB |
| Graph-only lookups ({kw['sample_size']}) | {kw['lookup_ms']:.2f} ms ({kw['lookup_ms'] / kw['sample_size']:.4f} ms/lookup) |
| TemporalState lookups ({kw['sample_size']}) | {kw['state_ms']:.2f} ms ({kw['state_ms'] / kw['sample_size']:.4f} ms/lookup) |

See [PHASE4_GRAPH_AUDIT.md](PHASE4_GRAPH_AUDIT.md) for per-graph residual metrics.

## Indexer object counts

| Structure | Count |
|-----------|-------|
| Lunar months | {len(reg.lunar_months)} |
| Solar years | {len(reg.solar_years)} |
| Zodiac windows | {len(reg.zodiac_windows)} |
| Interval sets | {len(reg.intervals)} |

## Registry duration audit

### Lunar months
- Count: {r.lunar_month_count}
- Shortest: {r.lunar_shortest_s:.1f} s ({r.lunar_shortest_s / 86400:.2f} days)
- Longest: {r.lunar_longest_s:.1f} s ({r.lunar_longest_s / 86400:.2f} days)
- Average: {r.lunar_avg_s:.1f} s ({r.lunar_avg_s / 86400:.2f} days)

### Solar years
- Count: {r.solar_year_count}
- Shortest: {r.solar_shortest_s:.1f} s ({r.solar_shortest_s / 86400:.2f} days)
- Longest: {r.solar_longest_s:.1f} s ({r.solar_longest_s / 86400:.2f} days)
- Average: {r.solar_avg_s:.1f} s ({r.solar_avg_s / 86400:.2f} days)

### Zodiac windows
- Count: {r.zodiac_window_count}
- Shortest: {r.zodiac_shortest_s:.1f} s ({r.zodiac_shortest_s / 86400:.2f} days)
- Longest: {r.zodiac_longest_s:.1f} s ({r.zodiac_longest_s / 86400:.2f} days)
- Average: {r.zodiac_avg_s:.1f} s ({r.zodiac_avg_s / 86400:.2f} days)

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
"""


if __name__ == "__main__":
    raise SystemExit(main())
