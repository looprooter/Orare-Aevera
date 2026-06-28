# ALIGNMENT_SPECIFIER

**Status:** Phase 9.5 — alignment constraint contract for `calendar_v1-0-1`.

> **CALENDAR_SPECIFIER** = grammar (structure rules)  
> **ALIGNMENT_SPECIFIER** = punctuation (anchor constraints)  
> **CALENDAR_INDEXER** = sentence builder  
> **CALENDAR_SYNTHESIZER** = grouping for readers  
> **UI** = typography

---

## Separation of concerns

| Layer | Responsibility |
|-------|----------------|
| **SPECIFIER** | WHAT must be true |
| **INDEXER** | WHAT exists |
| **SYNTHESIZER** | HOW it is grouped |
| **UI** | HOW it looks |

**ALIGNMENT_SPECIFIER** defines **alignment constraints only**.

It does **not** define:

- structure
- indexing algorithms
- layout
- rows, panels, padding, overflow, or grid construction

---

## Alignment rules (frozen)

### Rule 1 — Solar year alignment

The **Solar Year** begins at **Aries ingress**.

**Aries Day 1 MUST equal Solar Year Day 1.**

No exceptions. No recalculation downstream.

Constant: `SOLAR_YEAR_START_SIGN = "ARIES"`

### Rule 2 — Season alignment

Equinoxes and solstices **MUST** occur on **Day 1** of their respective solar months:

| Solar month | Seasonal anchor (Day 1) |
|-------------|-------------------------|
| Aries | Vernal Equinox |
| Cancer | Summer Solstice |
| Libra | Autumnal Equinox |
| Capricorn | Winter Solstice |

These are **hard anchor points**.

Constants: `SEASONAL_MONTH_1_ANCHOR_BY_SIGN`, `SEASONAL_MONTH_1_ANCHOR_BOUNDARY_IDS`

### Rule 3 — Lunar week alignment

Lunar phases **MUST** anchor lunar weeks at **Day 1**:

| Phase | Position |
|-------|----------|
| New Moon | Day 1 |
| First Quarter | Day 1 |
| Full Moon | Day 1 |
| Last Quarter | Day 1 |

No phase may appear mid-week as a **primary anchor**.

Constants: `LUNAR_WEEK_ANCHORS`, `LUNAR_WEEK_ANCHOR_BOUNDARY_IDS`

### Rule 4 — Phase-to-column alignment

Each lunar week has **fixed column semantics**:

| Column | Meaning |
|--------|---------|
| 1 | Anchor phase day |
| 2–8 | Derived illumination progression |

Column mapping is **deterministic** and **identical across all weeks**.

Constants: `ANCHOR_COLUMN_INDEX = 1`, `DERIVED_ILLUMINATION_COLUMN_START/END`

Illumination label maps live in parent `specification.py` (grammar).  
This rule states the **constraint** only.

### Rule 5 — Column position is semantically fixed

Day position in a lunar week **MUST equal** column index:

```
Day 1 → Column 1
Day 2 → Column 2
…
Day 8 → Column 8 (when present)
```

**Prohibited:**

- reflow
- dynamic re-centering
- UI-driven re-indexing

Validator: `day_position_matches_column()`, `validate_lunar_week_column_assignment()`

### Rule 6 — Solar–lunar coupling

Solar month days and lunar month days are **temporally coupled 1:1**.

They share:

- identical start instant
- identical end instant

**Display:** only solar numbering is shown in month cells.

### Rule 7 — Alignment is not structure

Alignment rules do **not** define:

- rows
- columns (as layout grid)
- panels
- padding
- overflow
- grid layout

They define **anchor constraints** only.

### Rule 8 — Indexer must respect alignment

`DYNAMIC_CYCLE_INDEXER` and `CALENDAR_INDEXER` **must not** violate alignment constraints.

If a conflict arises between derived grouping and alignment:

> **Alignment rules override derived grouping logic.**

Flag: `INDEXER_MUST_RESPECT_ALIGNMENT = True`

### Rule 9 — Synthesizer must not re-align

`CALENDAR_SYNTHESIZER` **must not** alter or re-anchor temporal structure.

It may **only group**.

It must **never**:

- shift anchors
- reinterpret day positions
- reorder for aesthetics

Flag: `SYNTHESIZER_MUST_NOT_REALIGN = True`

---

## Long-term cleanup (not executed in Phase 9.5)

These are **not** indexer responsibilities and **not** alignment rules:

| Item | Target layer |
|------|--------------|
| `panel_membership` | CALENDAR_SYNTHESIZER |
| overflow flags | CALENDAR_SYNTHESIZER / API |
| illumination mapping (cols 2–8 derivation) | CALENDAR_SPECIFIER grammar / Synthesizer |
| 8-column chunking / row construction | CALENDAR_INDEXER / Synthesizer |

---

## Consumers

| Layer | May consume alignment rules? | May define alignment? |
|-------|------------------------------|------------------------|
| CALENDAR_INDEXER | **Yes** | No |
| DYNAMIC_CYCLE_INDEXER | **Yes** (validate only; target) | No |
| CALENDAR_SYNTHESIZER | **Read-only** (Rule 9) | **No** |
| API / UI | **No** | **No** |

---

## Related documents

- `../README.md` — full calendar grammar (`calendar_v1-0-1`)
- `docs/PHASE9_5_ALIGNMENT_SPECIFIER_AUDIT.md` — Phase 9.5 deliverable audit
