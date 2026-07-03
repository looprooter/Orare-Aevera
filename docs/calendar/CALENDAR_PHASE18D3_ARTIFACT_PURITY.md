# Phase 18D.3 — Artifact Purity & Indexer Elimination

**Date:** 2026-06-01  
**Phase tag:** 18D.3  
**Status:** Implemented

---

## Objective

Transform artifact mode from a hybrid that rebuilt indexer state at load time into a **pure read-only frozen dataset** suitable for packaging.

**Before:**
```
load_calendar_artifact()
  → CalendarLiveEngine.load_cache_from_graphs()
  → DynamicCycleIndexer + CalendarIndexer
  → serve panels (from JSON) + temporal APIs (from rebuilt cache)
```

**After:**
```
load_frozen_artifact()
  → JSON only (manifest, registry, temporal_index, month_panels)
  → serve all APIs from frozen tables
```

---

## Target Architecture

### Live mode (unchanged)
```
EVENT_GRAPHS → Indexers → SWAS → Projection → Panel Renderer → UI
```

### Artifact mode (new contract)
```
Artifact Bundle (JSON) → ArtifactPanelProvider (read-only) → UI
```

---

## Artifact Bundle (format v2 — additive)

```
calendar_v1-1-12/
  ├── manifest.json          # + artifact_format_version, purity_bundle
  ├── registry.json          # NEW — precomputed registry_summary body
  ├── temporal_index.json    # NEW — temporal lookup tables
  ├── swas_snapshot.json     # NEW — certification reference (cache key)
  ├── index.json
  └── month_panels/*.json
```

### `temporal_index.json`

Replaces runtime indexer lookups for:

- `calendar_snapshot()`
- `resolve_now()`
- `zodiac_window_index_at()` (via `zodiac_window_map`)
- `calendar_solar_year_index_at()` (via frozen ranges)
- `graph_lookup_snapshot()` (via frozen `event_graphs` + range tables)

Contains: `zodiac_window_map`, `solar_year_ranges`, `lunar_month_ranges`, `epoch_segment`, `event_graphs`, `structure`, plus placeholder arrays `mayan_time_buckets`, `now_snapshots`, `month_lookup`.

---

## New / Modified Components

| Component | Role |
|-----------|------|
| `CALENDAR/provider/artifact_loader.py` | Pure JSON ingestion → `FrozenArtifactBundle` |
| `CALENDAR/provider/artifact_purity.py` | Dev guardrails (`ArchitectureViolationError`) |
| `CALENDAR/provider/artifact_disk.py` | Uses `load_frozen_artifact` only; `cache` raises |
| `CALENDAR/provider/panels/artifact_provider.py` | Overrides temporal/navigation methods from frozen data |
| `CALENDAR/models/artifacts/compile.py` | Build-time: `build_temporal_index`, `build_frozen_registry_summary`, `build_swas_snapshot` |
| `scripts/refresh_artifact_purity_bundle.py` | In-place artifact refresh |

---

## Hard Forbidden in Artifact Mode

At runtime artifact load and panel provider paths:

- `CalendarLiveEngine.load_cache_from_graphs()`
- Indexer execution
- SWAS / projection / renderer execution
- `ArtifactDiskBackend.cache` access

Live pipeline is **unchanged**.

---

## PanelProvider Separation

| Mode | Provider | Behavior |
|------|----------|----------|
| live | `LivePanelProvider` | Full compute pipeline |
| artifact | `ArtifactPanelProvider` | JSON read-only |

`CalendarQueryAPI` continues to delegate exclusively to `PanelProvider`.

---

## Acceptance Tests

`tests/test_calendar_phase18d3_artifact_purity.py`:

1. **Indexer purity** — `load_cache_from_graphs` patched to fail; artifact still loads
2. **Cache forbidden** — `artifact.cache` raises
3. **Output parity** — live vs artifact month panel hash/sample comparison
4. **Frozen registry** — `registry_summary()` from `registry.json`
5. **Navigation / resolve_now** — frozen temporal tables

Phase 14 certification: **PASS** (after artifact refresh).

---

## Migration

Existing artifacts without `registry.json` / `temporal_index.json` will fail load with a clear rebuild message.

Refresh in place:
```bash
poetry run python scripts/refresh_artifact_purity_bundle.py --artifact-id calendar_v1-1-12
```

---

## Blockers Resolved

1. ~~Artifact load runs indexers~~ — **resolved**
2. ~~Temporal APIs depend on live cache~~ — **resolved** via `temporal_index.json`

## Next: Phase 18D.4

COSMOLOGY ↔ CALENDAR boundary isolation (Observatory decoupling).

---

*End of Phase 18D.3 artifact purity layer.*
