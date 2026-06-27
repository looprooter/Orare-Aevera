# CALENDAR Phase 15 — Artifact Lifecycle, Version Governance, and Release Registry

**Status:** Governance phase (no SWAS/indexer/projection output changes)

---

## Purpose

Phase 15 adds **lifecycle management** for event graphs and calendar artifacts. Engine versions (X/Y/Z) describe theoretical engines; **artifacts** are immutable outputs. Calendar release artifacts are never overwritten — each build creates a new lineage entry.

Phase 14 certification remains the correctness gate: `artifact == live` for the active release.

---

## Engine Versions vs Artifacts

### Engine axes (manual, user-controlled)

| Axis | Meaning | Examples |
|------|---------|----------|
| **X** | Cosmology engine | `cosmology_v1`, `cosmology_v2` |
| **Y** | Event resolver engine | `event_resolver_v1`, `event_resolver_v2` |
| **Z** | Calendar engine (indexer + SWAS + projection) | `calendar_engine_v12`, `calendar_engine_v13` |

### Generated artifacts

| Artifact | Produced by | Policy |
|----------|-------------|--------|
| **Event graph** | (X, Y) → `event_graph_vX-Y` | Development artifact — **rebuild overwrites** same X/Y pair |
| **Calendar** | `event_graph_vX-Y` + `calendar_engine_vZ` | Release artifact — **never overwrite** |

Calendar release examples:

- `calendar_v1-1-12`
- `calendar_v1-1-12(1)`
- `calendar_v1-1-12(2)`

Parentheses denote release lineage for the same engine axes. Each build allocates the next free id.

---

## Current Registries

Registries are authoritative. No filesystem scanning. No sorting directories.

### Event graph registry

**Path:** `CALENDAR/events/graphs/registry.json`

```json
{
  "current": "event_graph_v1-1"
}
```

API: `resolve_current_event_graph_id()`, `read_event_graph_registry()`

All graph consumers (`read_event_graph`, `CalendarLiveEngine`, `graphs_root`) resolve through this pointer.

### Calendar artifact registry

**Path:** `CALENDAR/models/artifacts/registry.json`

```json
{
  "current": "calendar_v1-1-12",
  "artifacts": [
    "calendar_v1-1-12",
    "calendar_v1-1-12(1)"
  ]
}
```

API: `resolve_current_artifact_id()`, `read_calendar_artifact_registry()`, `promote_calendar_artifact()`

`ArtifactDiskBackend(use_current=True)` loads `registry.current`.

---

## Build Workflow

```bash
python scripts/build_calendar_artifact.py
```

Behavior:

1. Reads base identity (default `calendar_v1-1-12`).
2. Allocates next non-colliding id via `allocate_next_artifact_id()`.
3. Compiles live engine output into a **new** folder.
4. Appends id to `registry.artifacts` (does **not** change `current`).

Examples:

| Existing folders | Next build creates |
|------------------|-------------------|
| (none) | `calendar_v1-1-12` |
| `calendar_v1-1-12` | `calendar_v1-1-12(1)` |
| `calendar_v1-1-12`, `calendar_v1-1-12(1)` | `calendar_v1-1-12(2)` |

**Never overwrites. Never deletes.**

---

## Promotion Workflow

```bash
python scripts/promote_calendar_artifact.py calendar_v1-1-12(2)
```

Updates only `registry.json`:

```json
{
  "current": "calendar_v1-1-12(2)"
}
```

No artifact files are modified.

---

## Provider Integration

```python
from CALENDAR.provider import create_calendar_provider

# Registry current (default artifact mode)
artifact = create_calendar_provider(mode="artifact")

# Explicit release
from CALENDAR.provider.artifact_disk import ArtifactDiskBackend
artifact = ArtifactDiskBackend(artifact_id="calendar_v1-1-12(2)")

# Registry current explicit flag
artifact = ArtifactDiskBackend(use_current=True)
```

Live mode resolves event graphs through `CALENDAR/events/graphs/registry.json` the same way.

---

## Manifest Metadata (additive)

Each calendar artifact manifest includes engine-axis metadata (Phase 15 additions):

```json
{
  "artifact_id": "calendar_v1-1-12",
  "cosmology_version": "cosmology_v1",
  "event_graph_id": "event_graph_v1-1",
  "calendar_engine_version": 12,
  "cosmology_engine_version": "1",
  "event_resolver_version": "1",
  "calendar_engine_version_axis": "12"
}
```

Existing certification fields are unchanged. Phase 14 checks continue to use the original manifest keys.

---

## Certification Relationship

Phase 14 proves `artifact == live` for a specific artifact id. Phase 15 does not alter certification logic.

After building a new release:

1. Run `python -m CALENDAR.validation.phase14_artifact_certification` against the new id (or promote after certifying).
2. Only promote artifacts that pass certification.

---

## Rollback Procedure

1. Identify a previously certified artifact in `registry.artifacts`.
2. Promote it:

   ```bash
   python scripts/promote_calendar_artifact.py calendar_v1-1-12(1)
   ```

3. Restart consumers using `create_calendar_provider(mode="artifact")` (they read `current`).

Historical artifacts remain on disk for forensic reproducibility.

---

## Event Graph Overwrite Policy

Event graphs (`event_graph_vX-Y`) are development artifacts. Rebuilding the same X/Y pair **overwrites** the bundle directory. Only one active graph per X/Y pair.

The package-level `registry.json` selects which bundle is **current** for runtime resolution.

---

## Invariants (unchanged)

- Phase 14 certification passes for `calendar_v1-1-12`
- 444-window structural + SHA256 equality
- `CalendarQueryAPI` live and artifact modes unchanged in behavior
- SWAS output unchanged
- No artifact folder is overwritten by the build script
- Registry is authoritative for current selection

---

## Tests

`tests/test_calendar_phase15_artifact_lifecycle.py` — registry resolution, promotion, numbering, provider loading, backward compatibility.
