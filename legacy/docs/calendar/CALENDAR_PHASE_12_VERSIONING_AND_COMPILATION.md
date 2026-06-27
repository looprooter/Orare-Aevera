# CALENDAR Phase 12 — Versioning & Compilation

## 3-axis calendar identity

```
calendar_v{X}-{Y}-{Z}
```

| Axis | Meaning | Current value |
|------|---------|---------------|
| **X** | Cosmology engine (cycles, astronomy) | `cosmology_v1` |
| **Y** | Event graph (EventResolver output) | `event_graph_v1-1` |
| **Z** | Calendar engine (SWAS + projection + ECL) | `12` (SWAS 11.18) |

Default artifact: **`calendar_v1-1-12`**

## Two runtime modes

### Live engine (dev)

```
CALENDAR/models/calendar_live/
```

- `CalendarLiveEngine` — full recomputation pipeline
- `CalendarQueryAPI(mode="live")` — default
- SWAS compiled **once per cache key** via `CALENDAR/state/compiled_cache.py`
- Month panels reuse memoized `SwasWeekModel` + `PanelProjectionMap`

### Frozen artifact (production)

```
CALENDAR/models/artifacts/calendar_v1-1-12/
```

- Precomputed month panels on disk
- `CalendarQueryAPI(mode="artifact")` — O(1) lookup, **no SWAS execution**
- Built by `scripts/build_calendar_artifact.py`

## Pipeline

```
COSMOLOGY (X)
  → EventResolver
  → event_graph_v{X}-{Y}/
  → DynamicCycleIndexer + CalendarIndexer
  → SWAS reconciler (Z) + ECL
  → projection (panel + month)
  → [live: compiled_cache] | [artifact: JSON bundle]
  → UI
```

## Dual-truth (unchanged)

| Layer | Identity field | Role |
|-------|----------------|------|
| Indexer | `lunar_week_index` | Astronomical / structural truth |
| SWAS | `week_id` | Constraint-transformed partition |

## Build artifact

```bash
python scripts/build_calendar_artifact.py --artifact-id calendar_v1-1-12
```

## API usage

```python
from CALENDAR.api import CalendarQueryAPI

live = CalendarQueryAPI(mode="live")
panel = live.month_panel(42)  # SWAS runs once, then cached

artifact = CalendarQueryAPI(mode="artifact")
panel = artifact.month_panel(42)  # precomputed JSON lookup
```

## Migration notes

- `CALENDAR/_archive/legacy_models/calendar_v1/` → archived Phase 12 shim to `calendar_live`
- `CALENDAR/_archive/legacy_graphs/cosmology_v1/` → archived Phase 3 bundle; canonical is `event_graph_v1-1/`
- Phase 11.18 SWAS Rule C logic is unchanged — only compile caching added
