# CALENDAR_SPECIFIER

**Status:** Phase 9.5 — calendar grammar (`calendar_v1-0-1`) + alignment constraints (`ALIGNMENT_SPECIFIER`).

> CYCLES define **astronomical geometry**.  
> CALENDAR_SPECIFIER defines **calendar geometry** (grammar).  
> ALIGNMENT_SPECIFIER defines **anchor constraints** (punctuation).  
> Neither layer contains timestamps.

---

## Pipeline position

```
CYCLES
  ↓
EVENT_RESOLVER
  ↓
EVENT_GRAPHS                    ← immutable timestamp truth
  ↓
DYNAMIC_CYCLE_INDEXER           ← astronomical cycle instances only (target)
  ↓
CALENDAR_SPECIFIER              ← grammar / structure rules (this package)
  └─ ALIGNMENT_SPECIFIER        ← anchor constraints only (Phase 9.5)
  ↓
CALENDAR_INDEXER                ← calendar instances from registry + spec
  ↓
CALENDAR_SYNTHESIZER
  ↓
CALENDAR_STATE
  ↓
API
  ↓
UI
```

**Important:** `DYNAMIC_CYCLE_INDEXER` must **not** import or consume `CALENDAR_SPECIFIER`.  
The specifier is consumed exclusively by `CALENDAR_INDEXER` when assigning calendar-specific structure.

During Phase 9, legacy code still performs calendar indexing inside `DYNAMIC_CYCLE_INDEXER`.  
That coupling is documented as **technical debt** pending migration to `CALENDAR_INDEXER`.

---

## Version identity (3-axis model)

```
calendar_vA-B-C
```

| Axis | Token | Meaning |
|------|-------|---------|
| **A** | `cosmology_v1` | Cosmology engine — physics model |
| **B** | `event_graph_v1-0` | Event graph generation — resolver + graph revision |
| **C** | `calendar_v1-0-1` | Calendar specification — rules + alignment |

Filesystem-safe: **hyphens only** (`calendar_v1-0-1`), never `calendar_v1.0.0`.

| Token | Value |
|-------|-------|
| Current spec id | `calendar_v1-0-1` |
| Previous spec id | `calendar_v1-0-0` |
| Event graph id | `event_graph_v1-0` |
| Legacy model id | `calendar_v1.0` (EVENT_GRAPHS metadata) |
| Cosmology engine | `cosmology_v1` |

### Revision history

| Spec id | Change |
|---------|--------|
| `calendar_v1-0-0` | Phase 9 — initial CALENDAR_SPECIFIER grammar |
| `calendar_v1-0-1` | Phase 9.5 — ALIGNMENT_SPECIFIER constraints (no cosmology/graph change) |

Examples:

- `calendar_v1-0-0` — Cosmology 1, graph 0, spec 0
- `calendar_v1-0-1` — same engine and graph, alignment constraints added
- `calendar_v1-1-0` — same engine, new graph branch, fresh spec branch

Machine-readable constants live in `specification.py`, `version.py`, and `ALIGNMENT_SPECIFIER/`.  
**This README and `ALIGNMENT_SPECIFIER/README.md` are authoritative English specifications.**

---

## Alignment rules (Phase 9.5)

Full detail: **`ALIGNMENT_SPECIFIER/README.md`**.

| Rule | Summary |
|------|---------|
| **ALIGN-1** | Solar year begins at Aries ingress; Aries Day 1 = Solar Year Day 1 |
| **ALIGN-2** | Equinoxes/solstices on Day 1 of Aries, Cancer, Libra, Capricorn |
| **ALIGN-3** | Quarter phases anchor Day 1 of lunar weeks |
| **ALIGN-4** | Column 1 = anchor phase; columns 2–8 = derived illumination |
| **ALIGN-5** | Day position N **must** equal column N (no reflow) |
| **ALIGN-6** | Solar/lunar days share identical intervals; display solar ordinal only |
| **ALIGN-7** | Alignment ≠ structure (no rows/panels/padding/overflow here) |
| **ALIGN-8** | Indexer must respect alignment; alignment wins conflicts |
| **ALIGN-9** | Synthesizer must not re-align; group only |

**Layer contract:**

```
SPECIFIER = WHAT MUST BE TRUE
INDEXER   = WHAT EXISTS
SYNTHESIZER = HOW IT IS GROUPED
UI        = HOW IT LOOKS
```

---

## calendar_v1-0-0 grammar rules

### Rule 1 — Solar year anchor

The **Solar Year** begins at **Aries ingress** (tropical zodiac).

**Aries Day 1** is **Solar Year Day 1** for numbering within the tropical year cycle.

Implementation note: `calendar_solar_year_index` also recognizes an **Epoch Segment** (Calendar Year 0) before the first vernal equinox — see `docs/YEAR_ZERO.md`. That epoch policy is part of calendar_v1-0-0 and coexists with Rule 1.

### Rule 2 — Seasonal boundaries on zodiac Day 1

Seasonal boundaries occupy **Day 1** of their associated zodiac month:

| Zodiac month | Seasonal boundary (Day 1) |
|--------------|---------------------------|
| Aries | Vernal Equinox |
| Cancer | Summer Solstice |
| Libra | Autumnal Equinox |
| Capricorn | Winter Solstice |

These are **structural constraints**: the calendar model expects each listed ingress month to open with its named seasonal event. Actual alignment depends on resolved EVENT_GRAPH timestamps; the rule states intent, not a solver constraint.

### Rule 3 — Lunar weeks from lunar phases

**Lunar weeks** are defined by **lunar phase transits**.

A lunar week **starts** at:

- New Moon
- First Quarter
- Full Moon
- Last Quarter

Each phase transit occupies **Day 1** of its lunar week (Month Panel Rule C).

### Rule 4 — Lunar month

A **lunar month** is **New Moon → New Moon** — one complete synodic phase cycle.

Graph boundary: `new_moon` events in `lunar_phase` EVENT_GRAPH.

### Rule 5 — Solar/lunar day coupling

Every **Solar Month Day** (zodiac-window day) is associated with exactly one **Lunar Month Day** for the same underlying time interval.

- Association is **temporal**, not ordinal.
- Both refer to the same half-open interval `[start, end)`.
- They start at the same instant and end at the same instant.
- **Only the solar day ordinal** (`day_ordinal` within the zodiac window) is displayed in month panel cells.

There is no separate lunar day number in the month grid display.

### Rule 6 — Discrete lengths from transit timing

Calendar lengths are **discrete approximations** derived from actual transit durations.

- No fixed month length
- No fixed year length
- No fixed lunar-week length (weeks may span fewer than eight day slots)

Everything derives from resolved event timing plus the SI-day partition policy (Rule 7).

### Rule 7 — Authoritative calendar days

Calendar days are **authoritative indexed intervals**:

```
[day_start, day_end)
```

- Generated by **CALENDAR_INDEXER** (target) from zodiac window bounds and `CALENDAR_DAY_SECONDS`.
- **Never recomputed** downstream (API, UI).
- Ordinals assigned by sequential partition index, not `floor((t - t0) / 86400)`.

See also `docs/CALENDAR_DAY_DEFINITION.md`.

### Rule 8 — Leap seconds

Leap seconds **do not** affect calendar indexing.

- Indexing uses **Mayan Atomic Time** only.
- Leap seconds affect **display conversions** (UTC labels) only.
- They must never alter day boundaries or ordinals.

### Rule 9 — UI display-only

Calendar structure is authoritative upstream.

UI must **never**:

- compute day numbers
- compute week numbers
- compute month membership
- compute overflow membership
- infer lunar phase labels

UI **only displays** indexed structures.

---

## Month panel specification

The month panel is a **structural view** defined by this specification, not a visual layout choice.

### Rule A — Rows are lunar weeks

Each **row** represents one **lunar week** — the interval beginning at a quarter phase anchor (Rule 3).

A lunar week row is **never split** merely because a zodiac month boundary occurs within it.

### Rule B — Columns are day position within the lunar week

| Column | Meaning |
|--------|---------|
| 1 | Day 1 of the lunar week |
| 2 | Day 2 |
| 3 | Day 3 |
| 4 | Day 4 |
| 5 | Day 5 |
| 6 | Day 6 |
| 7 | Day 7 |
| 8 | Day 8 (when present) |

Maximum eight columns (`LUNAR_WEEK_MAX_COLUMNS`). Fewer days produce **padding slots** at render time (UI/API filler — not calendrical objects).

This mapping is **structural**, not visual.

### Rule C — Column 1 is the phase transition day

Column 1 always contains the phase transition day:

- New Moon
- First Quarter
- Full Moon
- Last Quarter

### Rule D — Illumination labels (columns 2–8)

| Week anchor (column 1) | Columns 2–8 label |
|------------------------|-----------------|
| New Moon | Waxing Crescent |
| First Quarter | Waxing Gibbous |
| Full Moon | Waning Gibbous |
| Last Quarter | Waning Crescent |

Column 1 displays the quarter anchor label itself.

Machine-readable map: `ILLUMINATION_BY_WEEK_ANCHOR` in `specification.py`.

### Rule E — Overflow days remain visible

Overflow days (from adjacent zodiac windows sharing a lunar week row) **remain visible**.

- A lunar week is **not** split at zodiac month boundaries.
- Rows represent **lunar structure first**.
- Month panels apply **overflow styling** (dimmed/dashed) at display time.

Panel visibility membership is a **synthesizer/API projection** (see Phase 8E audit), not astronomical truth.

---

## Package contents

| Module | Role |
|--------|------|
| `specification.py` | Frozen `CalendarSpecification`, grammar constants |
| `version.py` | 3-axis version parsing (`calendar_vA-B-C`, `event_graph_vA-B`) |
| `ALIGNMENT_SPECIFIER/` | Anchor alignment constraints (Phase 9.5) |
| `README.md` | Authoritative English grammar (this file) |

---

## Consumers

| Layer | Consumes specifier? |
|-------|---------------------|
| DYNAMIC_CYCLE_INDEXER | **No** (astronomical indexing only) |
| CALENDAR_INDEXER | **Yes** |
| CALENDAR_SYNTHESIZER | **No** (organizes calendar registry output) |
| API / UI | **No** (display indexed output) |

---

## Related documents

- `ALIGNMENT_SPECIFIER/README.md` — alignment constraint contract (Phase 9.5)
- `docs/PHASE9_5_ALIGNMENT_SPECIFIER_AUDIT.md` — Phase 9.5 audit
- `docs/PHASE8E_ONTOLOGY_AUDIT.md` — policy leakage audit
- `docs/PHASE9_CALENDAR_SPECIFIER_AUDIT.md` — Phase 9 migration inventory
- `docs/CALENDAR_DAY_DEFINITION.md` — SI-day partition detail
- `docs/YEAR_ZERO.md` — Epoch Segment / Calendar Year 0
