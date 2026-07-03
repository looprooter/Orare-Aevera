# TIME_MODEL Audit

**Phase:** CALENDAR architecture stabilization (read-only audit)  
**Scope:** `CALENDAR/` time usage + COSMOLOGY interfaces consumed by CALENDAR  
**COSMOLOGY:** Not modified

---

## Executive summary

CALENDAR operates entirely in **Mayan atomic seconds** (`mayan_atomic_s`) — a continuous real-valued timeline with **no leap-second discontinuities in the solver path**. UTC appears only in EVENT_GRAPHS audit metadata and in COSMOLOGY's `TimeScales` display fields. **No UTC, timezone, or leap-second logic exists inside CALENDAR event solving.**

One **product-spec gap**: Year 0 / Year 1 numbering semantics are partially implemented but not fully documented in CALENDAR code.

---

## Canonical time anchors (COSMOLOGY)

| Anchor | Instant | Role | t atomic |
|--------|---------|------|----------|
| **Mayan Epoch** | 2012-12-21 11:11:37 UTC | Calendrical `t = 0` | `0.0` |
| **Winter solstice 2012** | 2012-12-21 11:11:37.627 UTC | JPL validation reference | `+0.627` s |
| **J2000.0** | 2000-01-01 12:00:00 TT | Ephemeris series origin | ≈ `−409360297` s |

Source: `COSMOLOGY/utils/constants.py`, `docs/TIME_SYSTEMS.md`

**Verified:** Mayan Epoch and winter solstice are **distinct** (627 ms). Epoch is symbolic atomic origin; solstice is observatory validation anchor.

---

## What EVENT_RESOLVER operates in

| Aspect | Finding |
|--------|---------|
| Input `t_after` | `float` Mayan atomic seconds |
| Output `mayan_atomic_s` | Same continuous axis |
| COSMOLOGY call | `compute_state(t)` — `t` is atomic |
| Ephemeris internally | TT via `compute_time_scales(t)` inside COSMOLOGY |
| Leap seconds in solver | **None** — atomic layer treated TAI-equivalent |
| UTC in solver | **None** |

**Conclusion:** Event timestamps are **atomic / continuous** for all root-finding. Leap seconds affect UTC display only, at COSMOLOGY boundary.

---

## COSMOLOGY time pipeline (read-only)

```
t_atomic (Mayan seconds)
    → compute_time_scales(t)
        → mayan_epoch_to_datetime(t) → UTC datetime (piecewise linear + leap table)
        → TAI, TT, TDB, JD variants
    → ephemeris backends use t for VSOP87 / lunar series
```

Key implementation: `COSMOLOGY/time/scales.py`

- `t_utc = t_atomic` (atomic **identified** with UTC timeline modulo leap-second table offset from epoch)
- `TT = TAI + 32.184 s` constant
- Leap seconds via `tai_minus_utc_seconds(utc_dt)` from IERS table

CALENDAR never calls `compute_time_scales` directly today — only `compute_state`.

---

## CALENDAR time field inventory

| Location | Field / usage | Scale |
|----------|---------------|-------|
| `BoundaryEvent.mayan_atomic_s` | Event timestamp | Atomic |
| `SolveResult.mayan_atomic_s` | Root timestamp | Atomic |
| `TemporalPosition.mayan_atomic_s` | Query instant | Atomic |
| `EventInterval.start/end` | Interval bounds | Atomic |
| `storage.py` `generated_utc` | File audit stamp | UTC ISO (metadata only) |
| Tests `t_j2000` | via `mayan_seconds_since_epoch` | UTC → atomic conversion at test setup |

**No CALENDAR module performs UTC ↔ atomic conversion during solving or synthesis.**

---

## UTC assumptions inside CALENDAR

| Found? | Details |
|--------|---------|
| **No** | Event logic |
| **No** | Synthesizer / indexer |
| **Yes (metadata only)** | `write_event_graph`, `write_registry` use `datetime.now(timezone.utc)` |

**Risk level:** Negligible — audit timestamps do not affect physics.

---

## Local time / timezone assumptions

| Found? | Details |
|--------|---------|
| **No** | CALENDAR has zero timezone / observer location logic |
| **No** | DST handling |

**Aligned with spec:** "NEVER use timezone in calculations."

---

## Leap-second influence on solver correctness

### Can leap seconds affect EVENT_RESOLVER?

**Theoretically at sub-second:** COSMOLOGY maps atomic `t` to ephemeris TT through leap-second table. The table introduces **piecewise linear** UTC↔TAI relationship. For event boundaries (angles), solver tolerance is ~1e-6 degrees in time — far coarser than 1 s.

### Practical assessment

| Concern | Assessment |
|---------|------------|
| Root finding on angles | **Not sensitive** to 1 s leap discontinuities |
| Atomic continuity | `t` is float seconds — **continuous variable** |
| UTC display round-trip | COSMOLOGY concern, not CALENDAR |
| Event graph audit `generated_utc` | Irrelevant to correctness |

**Conclusion:** Leap seconds **cannot materially affect** boundary solver correctness at current tolerances. They must remain excluded from CALENDAR logic.

---

## Year numbering semantics

### Product spec (from protocol)

| Concept | Rule |
|---------|------|
| Mayan Epoch | `t = 0`, winter solstice origin, **independent from Year 1** |
| Year 0 | Epoch → first vernal equinox |
| Year 1 | First vernal equinox → second vernal equinox |

### Current implementation

**File:** `CALENDAR/CALENDAR_MODELS/calendar_v1/year_model.py`

```python
# build_solar_years: pairs consecutive vernal_equinox events
# index i for interval [equinox[i], equinox[i+1])
# year_index_at returns i when t in that interval
```

| Spec item | Implemented? |
|-----------|--------------|
| VE → VE years | ✅ |
| Index starting at 0 for first complete interval | ✅ |
| Explicit "Year 0" epoch segment (t=0 → first VE) | ⚠️ **Partial** — only if first equinox event after epoch defines interval; no explicit Year 0 type |
| Distinction Year 0 vs Year 1 in API | ⚠️ Not documented in code |

**Gap:** `build_solar_years` requires **two or more** equinox events. Period before first solved equinox has `year_index_at = None`. Spec says Year 0 covers epoch→first VE — indexer should expose this as index `0` or explicit `YearZeroSegment`.

---

## Winter solstice vs vernal equinox origins

| Concept | Longitude | Used for |
|---------|-----------|----------|
| Winter solstice 2012 | Sun λ = 270° | Mayan Epoch alignment / validation |
| Vernal equinox | Sun λ = 0° | **Year indexing** |

CALENDAR seasonal cycle uses equinoxes/solstices at 0°/90°/180°/270° — **consistent**.

Mayan Epoch instant is **not exactly** a solstice second in atomic vs published JPL (627 ms offset) — documented in COSMOLOGY, not a CALENDAR bug.

---

## Builder display-time COSMOLOGY call

**File:** `CALENDAR/CALENDAR_MODELS/calendar_v1/builder.py` `temporal_state_at`

```python
state = self._state_at(mayan_atomic_s)  # single evaluation for display
```

Uses live geometry for:
- `active_solar_sign` (longitude → sign via `// 30`)
- `sun_longitude_deg`, `lunar_elongation_deg` metadata

**Assessment:** Not a time-model violation — query-time display only. Sign could be derived from zodiac **events** instead to avoid COSMOLOGY here (future optimization).

---

## Hidden inconsistencies

| Issue | Severity | Notes |
|-------|----------|-------|
| Field name `mayan_atomic_s` vs spec `t_event` | Low | Naming only |
| `SolveResult.mayan_atomic_s` vs `t_atomic` in TimeScales | Low | Same value, different names |
| `load_or_resolve` may return events not covering query `t` | Medium | Horizon / cache policy, not time scale |
| Year 0 not explicit | Medium | Product spec vs implementation |
| `generated_utc` on graphs suggests UTC authority | Low | Misleading naming — audit only |

---

## Aevaran / Mayan naming

| Legacy | Current |
|--------|---------|
| Historical “Oracle Epoch” (docs) | **Mayan Epoch** (code constants) |
| `oracle_epoch` (Horizons filenames) | Frozen for audit compatibility |
| `mayan_atomic_s` | Canonical CALENDAR field |
| `ast_oracle_time` (serialization key) | Frozen API field — Aevaran Time in UI |

CALENDAR code uses **Mayan** naming consistently. No `oracle_*` in CALENDAR Python modules.

---

## Recommendations (documentation / future implementation)

1. **Document Year 0** explicitly in indexer — interval `[0, first_vernal_equinox)`.
2. **Rename or annotate** `generated_utc` → `generated_at_utc_audit` in graph schema.
3. **Keep solver on atomic `t` only** — no UTC conversion in CALENDAR.
4. **Optional:** derive `active_solar_sign` from zodiac event graph instead of live longitude.
5. **Add** `TIME_MODEL.md` cross-link in `CALENDAR/README.md` pointing to this audit.

---

## Verification checklist

| Check | Result |
|-------|--------|
| Mayan Epoch at t=0 | ✅ COSMOLOGY `MAYAN_EPOCH` |
| Solver uses atomic continuous t | ✅ |
| No UTC in event logic | ✅ |
| No timezone in CALENDAR | ✅ |
| Leap seconds isolated to COSMOLOGY scales | ✅ |
| Year indexing from equinox events | ✅ (Year 0 edge case partial) |
| J2000 not used as calendar origin | ✅ |

---

## Conclusion

**Time model is sound for solver correctness.** CALENDAR correctly treats Mayan atomic seconds as the sole internal timeline. No hidden UTC or leap-second contamination exists in `EVENT_RESOLVER` or `CALENDAR_SYNTHESIZER`. Remaining work is **semantic** (Year 0 labeling) and **naming** (audit UTC fields), not mathematical.
