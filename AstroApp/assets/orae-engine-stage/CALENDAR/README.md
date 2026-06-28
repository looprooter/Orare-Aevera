# CALENDAR — Structure compiler over physical time

> **CYCLES define geometry. EVENT_RESOLVER discovers timestamps. EVENT_GRAPHS preserve truth. DYNAMIC_CYCLE_INDEXER assigns astronomical structure. CALENDAR_SPECIFIER defines calendar policy. CALENDAR_INDEXER assigns calendar structure. Everything downstream may organize events, but nothing downstream may alter or invent them.**

```
COSMOLOGY (cosmology_v1, frozen)
        ↓
EVENT_RESOLVER (single-boundary root solver)
        ↓
EVENT_GRAPHS (immutable event archive)
        ↓
DYNAMIC_CYCLE_INDEXER (astronomical cycle instances)
        ↓
CALENDAR_SPECIFIER (calendar_v1-0-0 rules — no timestamps)
        ↓
CALENDAR_INDEXER (calendar-specific indexes)
        ↓
CALENDAR_SYNTHESIZER (presentation structure)
        ↓
CALENDAR_STATE (TemporalState)
        ↓
API → UI
```

## Version scheme

| Name | Meaning |
|------|---------|
| `cosmology_v1` | Frozen physics layer (COSMOLOGY package) |
| `calendar_v1-0-1` | Canonical calendar specification (Phase 9.5 alignment) |
| `calendar_v1-0-0` | Prior grammar-only revision |
| `event_graph_v1-0` | Event graph generation revision |
| `calendar_v1.0` | Legacy model id in EVENT_GRAPHS metadata |
| `mayan_atomic_s` | Internal time — seconds since Mayan Epoch |

See `CALENDAR/CALENDAR_SPECIFIER/README.md` for the full `calendar_v[engine]-[graph]-[spec]` convention.

## Quick start

```python
from CALENDAR import CalendarV1Builder

builder = CalendarV1Builder()
events = builder.resolve_events("lunar_phase", "new_moon", t_start=0.0, count=3)
cache = builder.build_cache({"lunar_phase": events})
state = builder.temporal_state_at(cache, mayan_atomic_s=0.0)
```

```python
from CALENDAR.CALENDAR_SPECIFIER import CALENDAR_V1_0_0, CALENDAR_SPEC_ID

assert CALENDAR_SPEC_ID == "calendar_v1-0-0"
```

## Layer rules

1. `EVENT_RESOLVER` — one boundary, one root, `residual_error` recorded
2. Universal S¹ angular residual for all angle cycles
3. `EVENT_GRAPHS` — write-once immutable ledger with horizon metadata
4. `DYNAMIC_CYCLE_INDEXER` — astronomical grouping only, no COSMOLOGY
5. `CALENDAR_SPECIFIER` — calendar policy + `ALIGNMENT_SPECIFIER` constraints
6. `CALENDAR_INDEXER` — calendar structure from registry + spec
7. `CALENDAR_SYNTHESIZER` — presentation from calendar registry, no rule assignment

See `docs/PHASE9_5_ALIGNMENT_SPECIFIER_AUDIT.md`, `docs/PHASE9_CALENDAR_SPECIFIER_AUDIT.md`, `docs/PHASE8E_ONTOLOGY_AUDIT.md`, `docs/PHASE3_EVENT_GRAPH_POPULATION.md`, and `docs/YEAR_ZERO.md`.
