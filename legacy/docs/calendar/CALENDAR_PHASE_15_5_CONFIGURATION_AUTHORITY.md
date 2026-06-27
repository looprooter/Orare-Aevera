# CALENDAR Phase 15.5 — Unified Configuration Authority

**Status:** Configuration centralization (no calendar logic changes)

---

## Purpose

Phase 15.5 introduces a **single user-facing configuration file** that declares:

- Live vs artifact runtime mode
- Engine lineage axes (X, Y, Z)

Everything else continues to derive lineage ids from this authority. **Release selection** (current event graph, current promoted artifact) remains registry-controlled per Phase 15.

---

## The One File

**Path:** `CALENDAR/config/calendar_settings.py`

```python
SETTINGS = CalendarSettings(
    mode="live",
    cosmology_version="1",
    event_resolver_version="1",
    calendar_engine_version="12",
)
```

Open this file to see:

| Setting | Meaning |
|---------|---------|
| `mode` | `"live"` or `"artifact"` — default runtime provider mode |
| `cosmology_version` | **X** — cosmology engine axis |
| `event_resolver_version` | **Y** — event resolver engine axis |
| `calendar_engine_version` | **Z** — calendar engine axis (indexer + SWAS + projection) |

---

## Engine Versions vs Releases

### Engine versions (user-controlled)

Edited in `calendar_settings.py`. Describe **development lineage**, not individual release folders.

| Axis | Field | Example id |
|------|-------|--------------|
| X | `cosmology_version` | `cosmology_v1` |
| Y | `event_resolver_version` | contributes to `event_graph_v1-1` |
| Z | `calendar_engine_version` | contributes to `calendar_v1-1-12` |

### Releases (registry-controlled)

Generated artifacts and promotion pointers — **not** in settings.

| Registry | Path | Controls |
|----------|------|----------|
| Event graph | `CALENDAR/events/graphs/registry.json` | `current` → `event_graph_vX-Y` |
| Calendar artifact | `CALENDAR/models/artifacts/registry.json` | `current` → `calendar_vX-Y-Z(...)` |

Build script allocates release suffixes `(1)`, `(2)`, … without overwriting. Promotion updates registry only.

---

## Derived Lineage Properties

`CalendarSettings` exposes canonical generators (no scattered string assembly):

| Property | Example |
|----------|---------|
| `SETTINGS.event_graph_lineage_id` | `event_graph_v1-1` |
| `SETTINGS.calendar_lineage_id` | `calendar_v1-1-12` |
| `SETTINGS.cosmology_engine_id` | `cosmology_v1` |
| `SETTINGS.calendar_version()` | `CalendarVersion` object |

`CALENDAR/models/versioning.py` re-exports constants (`EVENT_GRAPH_ID`, `DEFAULT_ARTIFACT_ID`, etc.) sourced from `SETTINGS` for backward compatibility.

---

## Mode Resolution Order

`create_calendar_provider()` and `resolve_calendar_mode()` use:

1. **Explicit** `mode=` argument (highest priority)
2. **`ORACLE_CALENDAR_MODE`** environment variable
3. **`SETTINGS.mode`**
4. Implicit default via settings (`"live"`)

Examples that remain valid:

```python
create_calendar_provider(mode="live")
create_calendar_provider(mode="artifact")
create_calendar_provider()  # uses SETTINGS.mode
```

---

## Integration Points

| Component | Reads from SETTINGS |
|-----------|---------------------|
| `create_calendar_provider()` | default mode |
| `scripts/build_calendar_artifact.py` | default `--artifact-id` base lineage |
| `CalendarVersion.default()` | X/Y/Z axes |
| `models/versioning.py` | all axis constants |
| Phase 14 certification | default artifact lineage id |
| Event graph lifecycle fallback | `event_graph_lineage_id` when registry missing |

**Unchanged:** registry promotion, artifact numbering, provider loading of `registry.current`, SWAS/indexer/projection, certification comparison logic, calendar outputs.

---

## Developer Workflow

### Live development

```python
# calendar_settings.py
mode = "live"
calendar_engine_version = "12"
```

Run and iterate on SWAS/indexer without artifact promotion.

### Freeze a release

```python
mode = "artifact"  # optional — for UI testing frozen bundle
```

```bash
python scripts/build_calendar_artifact.py
python scripts/promote_calendar_artifact.py calendar_v1-1-12(3)  # if desired
```

### New calendar engine generation

```python
calendar_engine_version = "13"
```

Downstream lineage automatically becomes `calendar_v1-1-13` — no manual string edits across the codebase.

---

## Tests

- `tests/test_calendar_phase15_5_configuration.py` — settings, lineage, mode resolution, provider defaults
- Phase 15 lifecycle tests — unchanged behavior
- Phase 14 certification — unchanged pass criteria

---

## Non-Goals

- No SWAS / indexer / projection changes
- No artifact schema changes
- No certification logic changes
- No registry promotion changes
- No release pointers in settings file
