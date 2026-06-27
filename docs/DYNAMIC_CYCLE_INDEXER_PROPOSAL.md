# DYNAMIC_CYCLE_INDEXER Proposal

**Phase:** CALENDAR architecture stabilization (design proposal)  
**Status:** Proposal only — **no implementation**

---

## Problem

`EVENT_RESOLVER` produces **unordered boundary timestamps** with identity `(cycle_id, boundary_id, t_event)`. The system lacks a dedicated layer to assign **meaning-indexed cycle instances**:

- Lunar month #37 (NM → FQ → FM → LQ)
- Solar year #12 (vernal equinox → vernal equinox)
- Zodiac year segment / sign occupancy windows

Today this logic is **scattered**:

| Current location | Function |
|------------------|----------|
| `CALENDAR_SYNTHESIZER/partitioning.py` | `group_lunar_months`, `partition_events` |
| `CALENDAR_MODELS/calendar_v1/year_model.py` | `build_solar_years`, `year_index_at` |
| `CALENDAR_MODELS/calendar_v1/lunar_overlay.py` | `phase_label_between_events` |
| `EVENT_RESOLVER/resolver.py` | `solve_sequence`, `solve_next_in_cycle` |

The locked architecture requires **physics discovers timestamps; structure interprets them**.

---

## Proposed layer

```
DYNAMIC_CYCLE_INDEXER/
├── __init__.py
├── indexer.py           # Main entry
├── rules.py             # Ordering / grouping rules per cycle kind
├── instances.py         # Dataclasses: LunarCycleInstance, SolarYearInstance, ...
└── README.md
```

**Pipeline position:**

```
EVENT_GRAPHS (read)
       ↓
DYNAMIC_CYCLE_INDEXER (label + group)
       ↓
CALENDAR_SYNTHESIZER (presentation / UI structure)
       ↓
CALENDAR_STATE
```

---

## Responsibilities

### MUST do

| Task | Description |
|------|-------------|
| Sort events | By `mayan_atomic_s` (stable sort, no reorder beyond sort) |
| Assign cycle indices | Integer labels per instance type |
| Group related events | e.g. all phase events in [NM_i, NM_{i+1}) |
| Build instance records | Start/end timestamps, duration, member events |
| Expose lookup | `year_index_at(t)`, `lunar_month_at(t)`, etc. |

### MUST NOT do

| Forbidden | Reason |
|-----------|--------|
| Call `COSMOLOGY` / `compute_state` | Physics layer only |
| Solve events / root find | Resolver only |
| Alter timestamps | Ledger immutable |
| Reorder events within same timestamp tie | Preserve solver output |
| Validate geometry | Not its job |
| Infer missing events | No interpolation |

---

## Inputs

```python
@dataclass(frozen=True)
class IndexerInput:
    cosmology_version: str
    calendar_model_id: str
    event_graphs: dict[str, tuple[BoundaryEvent, ...]]
    # Optional: indexing policy version
    rules_id: str = "dynamic_cycles_v1"
```

**Source:** Always from `EVENT_GRAPHS` (or in-memory equivalent after load). Never from live resolver during indexing.

---

## Outputs

```python
@dataclass(frozen=True)
class DynamicCycleRegistry:
    cosmology_version: str
    calendar_model_id: str
    lunar_months: tuple[LunarCycleInstance, ...]
    solar_years: tuple[SolarYearInstance, ...]
    zodiac_ingress_windows: tuple[ZodiacWindowInstance, ...]
    seasonal_quarters: tuple[SeasonalQuarterInstance, ...]
    # Future: retrograde windows, aspect windows
    metadata: dict[str, Any]


@dataclass(frozen=True)
class LunarCycleInstance:
    cycle_index: int
    events: tuple[BoundaryEvent, ...]  # sorted, subset of lunar_phase graph
    start_mayan_atomic_s: float        # first NM
    end_mayan_atomic_s: float          # next NM
    duration_mayan_atomic_s: float

@dataclass(frozen=True)
class SolarYearInstance:
    cycle_index: int
    start: BoundaryEvent               # vernal_equinox
    end: BoundaryEvent                 # next vernal_equinox
    duration_mayan_atomic_s: float
```

**Index semantics (calendar_v1.0):**

| Instance | Index origin | Rule |
|----------|--------------|------|
| `SolarYearInstance` | 0 | Interval from equinox[i] to equinox[i+1]; index i |
| Lunar month | 0 | Between consecutive `new_moon` events |
| Zodiac window | — | Between consecutive ingress events of same or any sign |

**Year numbering policy (from product spec):**

- **Year 0** = Mayan Epoch (t=0) → first vernal equinox interval (epoch segment)
- **Year 1** begins at first full vernal-equinox-to-equinox year after epoch

Indexer should expose explicit `year_index` consistent with `year_model.py` but document Year 0 edge case at epoch.

---

## Indexing rules (`rules.py`)

### Lunar month (NM → NM)

```
new_moons = sorted(events where boundary_id == "new_moon")
for i in 0 .. len(new_moons)-2:
    instance = events in [new_moons[i].t, new_moons[i+1].t)
    index = i
```

Equivalent to current `group_lunar_months` — **move verbatim**, do not change logic.

### Solar year (VE → VE)

```
equinoxes = sorted(events where boundary_id == "vernal_equinox")
for i in 0 .. len(equinoxes)-2:
    SolarYearInstance(index=i, start=equinoxes[i], end=equinoxes[i+1])
```

### Generic interval partition

```
partition_events(sorted_events) → consecutive pairs with index
```

### Phase label at t (derived lookup)

```
prior = max(events where t_event <= t)
return prior.metadata.label
```

Not indexing per se — **lookup helper** for `CALENDAR_STATE`.

---

## Interaction with EVENT_GRAPHS

| Direction | Behavior |
|-----------|----------|
| Indexer → Graphs | Read-only |
| Graphs → Indexer | Full cycle files for required kinds |
| Indexer → Graphs write | **Never** |

Indexer assumes graphs are **complete for the declared horizon**. If events are missing, instances are truncated — indexer does **not** request resolver fill-in.

---

## Interaction with CALENDAR_SYNTHESIZER

**Before (current):**

```
Event graphs → CalendarProjector.project() → grouping inside synthesizer
```

**After (proposed):**

```
Event graphs → DynamicCycleIndexer.index() → DynamicCycleRegistry
DynamicCycleRegistry → CalendarProjector.project() → CalendarStructure (presentation)
```

| Concern | Owner after change |
|---------|-------------------|
| NM→NM grouping | Indexer |
| Year indices | Indexer |
| Interval indexing | Indexer |
| UI-ready nesting / serialization | Synthesizer |
| Display labels / optional overlays | Synthesizer or STATE |

`CalendarProjector` becomes a **presentation mapper** over `DynamicCycleRegistry`, not a grouping engine.

---

## Migration plan

### Phase A — Extract without behavior change

1. Create `DYNAMIC_CYCLE_INDEXER/` package.
2. Move `group_lunar_months`, `build_solar_years`, `year_index_at`, `phase_label_between_events` into indexer module.
3. Re-export from old paths temporarily (deprecation shim).

### Phase B — Rewire pipeline

1. `CalendarV1Builder.build_cache` calls indexer before projector.
2. Remove grouping from `partitioning.py` or reduce to thin wrappers.
3. Delete `solve_sequence` / `solve_next_in_cycle` from resolver; graph builder loops `solve_next_event`.

### Phase C — Tests

1. Indexer tests on fixture graphs (no COSMOLOGY).
2. Golden instance counts for known horizons.
3. Assert indexer module has zero COSMOLOGY imports.

---

## API sketch

```python
class DynamicCycleIndexer:
    def index(
        self,
        event_graphs: dict[str, tuple[BoundaryEvent, ...]],
        *,
        cosmology_version: str = "cosmology_v1",
        calendar_model_id: str = "calendar_v1.0",
    ) -> DynamicCycleRegistry: ...

    def lunar_month_at(
        self, registry: DynamicCycleRegistry, mayan_atomic_s: float
    ) -> LunarCycleInstance | None: ...

    def solar_year_at(
        self, registry: DynamicCycleRegistry, mayan_atomic_s: float
    ) -> SolarYearInstance | None: ...
```

---

## Non-goals

- Retrograde window indexing (defer until retrograde graphs populated)
- Planetary aspect instances (future)
- Observer-local civil time
- Event validation against COSMOLOGY

---

## Success criteria

1. Zero COSMOLOGY imports in `DYNAMIC_CYCLE_INDEXER/`.
2. All cycle indices assigned deterministically from sorted events.
3. `EVENT_RESOLVER` has no sequence or grouping methods.
4. `CALENDAR_SYNTHESIZER` has no grouping rules — only presentation.
5. Same outputs as current system for equivalent input graphs (regression).

---

## One-sentence rule

**The indexer names and groups events that already exist; it never creates or changes them.**
