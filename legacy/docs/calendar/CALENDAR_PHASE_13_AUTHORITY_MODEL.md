# CALENDAR Phase 13 — Authority Model

**Status:** Formal architecture (Phase 11.18 SWAS frozen; Phase 12 compilation introduced)

---

## Three authority layers

CALENDAR is a **dual-truth + projection** system. Only Layers 1 and 2 carry structural authority. Layer 3 has none.

```
Layer 1 — Canonical Calendar Indexer (indexer/calendar/)
Layer 2 — SWAS Indexer (swas_reconciler/)
Layer 3 — Projection (projection/ + UI adapters)
```

---

## Layer 1 — Canonical Calendar Indexer

**Path:** `CALENDAR/indexer/calendar/` (+ `indexer/dynamic/` for astronomical registry)

**Authority:** PRIMARY calendar ontology

| Domain | Owner |
|--------|-------|
| Astronomical truth | DynamicCycleIndexer |
| Alignment / containment truth | anchor_first, anchor_containment |
| Lunar phase interval truth | lunar_week_builder |
| `lunar_week_index` | CalendarDayInstance, LunarWeekInstance |

**Produces:** `CalendarRegistry` (`calendar_days`, `lunar_weeks`, frozen anchor map metadata)

**Allowed outputs:**
- SI-day records with `lunar_week_index`, `lunar_week_day_index`
- Structural lunar week instances
- Epoch segment, anchor compliance metadata

**Forbidden outputs:**
- SWAS `week_id`
- Panel membership, overflow flags
- UI grid layout
- Zodiac-calendar week reinterpretation

**Note:** Future calendars may use **only Layer 1**. This is the canonical astronomical calendar.

---

## Layer 2 — SWAS Indexer (secondary index)

**Path:** `CALENDAR/swas_reconciler/`

**Authority:** Zodiac-calendar lunar-week reinterpretation

SWAS is **NOT** projection. SWAS is **NOT** rendering. SWAS is a **secondary index** derived from Layer 1 + event graphs.

| Component | Role |
|-----------|------|
| `lunar_week_assignment.py` | v1 Voronoi SI-day → anchor assignment |
| `v2_reconciler.py` | Rules B/C/D boundary reconciliation (frozen 11.18) |
| `v3_ecl.py` | Edge Fragment Lattice (display-oriented partition overlay) |
| `week_builder.py` | v1 partition + v2 pipeline assembly |

**Produces:** `SwasWeekModel` with `week_id`, `day_positions`, `day_to_week_id`

**Allowed outputs:**
- SWAS week partitions (`week_id`)
- Per-day SWAS positions within weeks
- ECL fragment lattice (overlay on SWAS weeks)

**Forbidden outputs:**
- Mutations to `CalendarRegistry`
- Panel rows, month layouts, UI metadata
- Direct UI rendering

**Intentional divergence:** `week_id` may differ from `lunar_week_index`. This is valid by design for the Zodiac Calendar.

---

## Layer 3 — Projection

**Path:** `CALENDAR/projection/`, `CALENDAR_UI_GRID_ADAPTER/`, `AstroApp/calendar_ui_v1/`

**Authority:** **NONE** (pure transformation)

**Consumes:**
- `CalendarRegistry` (Layer 1) — day records, indexer fields on cells
- `SwasWeekModel` (Layer 2) — week grouping for month rows
- `EclProjectionModel` (Layer 2 display overlay) — fragment rows

**Owns:**
- Panel membership / overflow (`panel_projection.py`)
- Month rows (`month_projection.py`)
- 9-column UI grid (`CALENDAR_UI_GRID_ADAPTER`)
- Cell display metadata

**Forbidden:**
- Writing to `CalendarRegistry` or `SwasWeekModel`
- Indexing logic (anchor assignment, week segmentation)
- SWAS reconciliation (Rules B/C/D)

---

## Provider layer (Phase 13)

**Path:** `CALENDAR/provider/`

Providers are **not truth layers**. They select **which compiled calendar bundle** consumers read.

| Provider | Backend | SWAS at request time? |
|----------|---------|----------------------|
| `MemoryCacheBackend` | Live engine + compiled_cache | Once per cache key |
| `ArtifactDiskBackend` | Frozen `calendar_vX-Y-Z/` | Never |

**Rule:** Application chooses provider **once**. All subsystems share the same provider instance.

---

## Data flow (canonical)

```
Event graphs + Cosmology
  → Layer 1: CalendarIndexer → CalendarRegistry
  → Layer 2: SWAS reconciler → SwasWeekModel (+ ECL)
  → Layer 3: projection → month panels / UI grid
  → Provider: serves panels to API / UI
```

---

## Non-negotiable invariants

1. Layer 1 truth is immutable after `CalendarIndexer.index()`.
2. Layer 2 is the **only** layer allowed to reinterpret week structure.
3. Layer 3 never alters Layer 1 or Layer 2.
4. `lunar_week_index` (Layer 1) ≠ `week_id` (Layer 2) — dual ontology is intentional.
