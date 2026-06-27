# COSMOLOGY Phase 17B — Live Output Architecture

**Status:** Implemented  
**Freeze:** `cosmology_v1` mathematics unchanged (`core/`, `ephemeris/`, `astronomy/`, `orientation/`, `time/`)

---

## Architectural rule

Two pipelines share **only** the frozen engine. No crossover.

```
COSMOLOGY UI Pipeline          CALENDAR Build Pipeline
─────────────────────          ───────────────────────
CosmicEngine                   CosmicEngine
     ↓                              ↓
Direct Metrics                 EVENT_RESOLVER
     ↓                              ↓
Derived Metrics                EVENT_GRAPHS
     ↓                              ↓
View Model                     INDEXERS
     ↓                              ↓
UI                             SYNTHESIZERS
                                    ↓
                               ARTIFACTS
```

Duplication of retrograde, aspects, illumination, etc. is **intentional** — each pipeline derives independently from engine outputs.

---

## Module layout

```
COSMOLOGY/output/
├── pipeline.py              build_live_output(engine, t)
├── direct/
│   ├── collector.py         collect_direct_metrics — ONLY layer that calls engine
│   ├── types.py             DirectMetrics
│   └── serialize.py
├── derived/
│   ├── builder.py           build_derived_metrics(direct) — pure, no engine
│   ├── types.py
│   └── serialize.py
└── view_model/
    ├── builder.py           build_view_model(direct, derived) — presentation only
    └── serialize.py
```

---

## Layer rules

### Direct Metrics
- **Purpose:** Lossless live export — everything cosmology_v1 knows at `t`
- **May call:** `CosmicEngine`, additive APIs, diagnostics readers
- **Must not:** Optimize away fields; ask "will UI use this?"
- **Includes:** Full `compute_state`, lunar pipeline diagnostics, SSB/EMB/body reference states, moon FD velocity

### Derived Metrics
- **Input:** `DirectMetrics` only
- **Must not:** Call engine, ephemeris, CALENDAR; cache; persist; schedule
- **Includes:** Geocentric planets, motion/retrograde, lunar illumination, aspects, orbital screening, eclipse candidates

### View Model
- **Input:** `DirectMetrics` + `DerivedMetrics`
- **Purpose:** Group, rename, UI-friendly structure
- **Must not:** Astronomy math, engine calls, timers

### UI / View Model refresh
- Polling (e.g. every 5s) lives in React only
- Each tick: `t` → `build_live_output(engine, t)` → rerender

---

## API

| Endpoint | Returns |
|----------|---------|
| `GET /cosmology/live` | View Model (default) |
| `GET /cosmology/live?include_direct=true` | + Direct Metrics |
| `GET /cosmology/live?include_derived=true` | + Derived Metrics |
| `GET /state` | Legacy diagnostics serialize (unchanged) |

---

## Python usage

```python
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.output import build_live_output, live_output_to_dict

engine = CosmicEngine(VSOP87Backend())
output = build_live_output(engine, t)
payload = live_output_to_dict(output)
```

---

## Tests

`tests/test_cosmology_phase17b_live_output.py` — direct exhaustiveness, derived purity (no engine imports), determinism, pipeline integration.
