# EVENT_GRAPHS Specification

**Phase:** CALENDAR architecture stabilization (design specification)  
**Status:** Formal contract — **not fully enforced in code today**

---

## Definition

`EVENT_GRAPHS` is the **immutable truth ledger** of boundary event timestamps produced by `EVENT_RESOLVER` against a specific cosmology version.

It is:

- **Write-once** (per generation run)
- **Append-only** (within a generation policy)
- **Read-many**
- **Never patched** after publication
- **Never partially regenerated** in place
- **Never used to infer missing events**
- **Never modified by downstream layers**

---

## Source of truth invariant

```
EVENT_GRAPH(cosmology_vX) = f(CYCLES, EVENT_RESOLVER, COSMOLOGY_vX)
```

| Input | Role |
|-------|------|
| `CYCLES` | Static boundary definitions (angles, rate crossings) |
| `EVENT_RESOLVER` | Root solver implementation version |
| `COSMOLOGY` version | Physics engine producing `CosmicState(t)` |

**Corollary:** If any of these change, graphs are **stale** and require **full recompute** — not incremental patch.

---

## Directory layout

```
CALENDAR/EVENT_GRAPHS/
├── cosmology_v1/
│   ├── registry.json
│   ├── solar_zodiac.json
│   ├── seasonal.json
│   ├── lunar_phase.json
│   ├── retrograde_mercury.json
│   └── ...
├── cosmology_v2/          (future)
└── cosmology_de441/       (future — alternate ephemeris)
```

### Isolation rule

Each cosmology version directory is **fully independent**. Timestamps from `cosmology_v1` MUST NOT be merged, deduplicated, or reconciled with `cosmology_de441` outputs.

---

## File formats

### Per-cycle graph (`{cycle_id}.json`)

```json
{
  "cosmology_version": "cosmology_v1",
  "cycle_id": "lunar_phase",
  "resolver_version": "calendar_v1.0",
  "generated_utc": "2026-06-01T12:00:00+00:00",
  "horizon": {
    "t_start_mayan_atomic_s": -409360297.0,
    "t_end_mayan_atomic_s": 631152000.0
  },
  "event_count": 1024,
  "events": [
    {
      "cycle_id": "lunar_phase",
      "boundary_id": "new_moon",
      "mayan_atomic_s": -408905926.118,
      "residual_error": 1.2e-9,
      "metadata": {}
    }
  ]
}
```

**Normative fields (target):**

| Field | Required | Notes |
|-------|----------|-------|
| `cosmology_version` | Yes | Must match parent directory |
| `cycle_id` | Yes | Matches filename |
| `events[].cycle_id` | Yes | Redundant but aids validation |
| `events[].boundary_id` | Yes | Static boundary from CYCLES |
| `events[].mayan_atomic_s` | Yes | Atomic seconds since Mayan Epoch |
| `events[].residual_error` | Yes | From solver at convergence |
| `generated_utc` | Yes | Build audit only — not used in physics |
| `metadata` | Optional | Static labels copied from CYCLES |

### Registry (`registry.json`)

```json
{
  "cosmology_version": "cosmology_v1",
  "generated_utc": "...",
  "cycles": {
    "solar_zodiac": "solar_zodiac.json",
    "seasonal": "seasonal.json"
  },
  "rules": "Storage only — events produced exclusively by EVENT_RESOLVER"
}
```

Registry is an **index**, not a computation artifact.

---

## Current implementation gaps

| Gap | Location | Risk |
|-----|----------|------|
| No `resolver_version` field | `storage.py` | Cannot audit solver drift |
| No `horizon` metadata | `storage.py` | Unclear coverage window |
| No `residual_error` in events | `event_definition.py` | Weaker audit trail |
| `write_event_graph` overwrites file | `storage.py` | Violates append-only if used incrementally |
| `load_or_resolve` truncates to `count` | `builder.py:95-96` | **Partial graph read** — forbidden |
| No immutability guard | — | Downstream could rewrite JSON |

---

## Operations

### Allowed

| Operation | Actor |
|-----------|-------|
| Full generation write | Resolver batch job / builder |
| Read events | Synthesizer, indexer, state layer |
| Validate checksum / count | CI / audit scripts |
| Full replace on cosmology bump | Maintainer with explicit version bump |

### Forbidden

| Operation | Reason |
|-----------|--------|
| Patch single event timestamp | Breaks ledger integrity |
| Fill missing events by interpolation | Not physics |
| Deduplicate across solver runs (partial) | Ambiguous authority |
| Modify from `CALENDAR_SYNTHESIZER` | Structure layer |
| Modify from `CALENDAR_STATE` | Presentation layer |
| Merge graphs from different cosmology versions | Incommensurable physics |

---

## Generation protocol (normative)

1. **Declare** cosmology version directory (e.g. `cosmology_v1/`).
2. **Declare** horizon `[t_start, t_end]` in Mayan atomic seconds.
3. For each cycle in `CYCLES/registry`:
   - For each boundary (or orchestrated boundary schedule):
     - Call `solve_next_event(cycle_id, boundary_id, t_after)` iteratively.
     - Append event; set `t_after = t_event + ε`.
   - Stop when `t_event > t_end`.
4. **Write** complete `{cycle_id}.json` atomically (write temp → rename).
5. **Write** `registry.json` listing all cycle files.
6. **Freeze** — mark read-only in process policy / CI.

**No partial writes** visible to readers. If generation fails mid-cycle, discard incomplete file.

---

## Relationship to other layers

```
EVENT_RESOLVER  ──writes──▶  EVENT_GRAPHS  ──reads──▶  DYNAMIC_CYCLE_INDEXER
                                    │
                                    └──reads──▶  CALENDAR_SYNTHESIZER
```

| Layer | EVENT_GRAPHS interaction |
|-------|-------------------------|
| `EVENT_RESOLVER` | **Write** (generation only) |
| `DYNAMIC_CYCLE_INDEXER` | **Read** — assign indices |
| `CALENDAR_SYNTHESIZER` | **Read** — build presentation |
| `CALENDAR_STATE` | **Read** via cache |
| `CALENDAR_MODELS/builder` | Orchestrates read/write — must not truncate |

---

## Versioning and reproducibility

Each graph file SHOULD record:

- `cosmology_version`
- `calendar_model_id` / resolver build id
- `generated_utc` (audit)
- Optional git SHA of CALENDAR package

Reproducibility test: regenerate graph for fixed horizon; compare `mayan_atomic_s` within solver tolerance.

---

## Storage API (`CALENDAR/EVENT_GRAPHS/storage.py`)

Current functions:

| Function | Compliant? | Notes |
|----------|------------|-------|
| `write_event_graph` | ⚠️ | Overwrite semantics — OK only for full generation |
| `read_event_graph` | ✅ | Read-only |
| `write_registry` | ⚠️ | Overwrite — OK at end of full generation |
| `graphs_root` / `cycle_graph_path` | ✅ | Path helpers only |

**Required additions (future):**
- `append_event_graph` with immutability flag OR explicit `write_event_graph_full_replace`
- Schema validation on read
- Reject writes to frozen graphs in CI

---

## One-sentence rule

**EVENT_GRAPHS stores what the solver proved; nothing else may alter those timestamps.**
