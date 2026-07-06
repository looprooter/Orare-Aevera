# Phase 5G — Temporal Contract

**Canonical Time Authority & Runtime Enforcement**

| Field | Value |
|-------|-------|
| Status | **Authoritative contract** (not an implementation proposal) |
| Supersedes | Ambiguous runtime-ownership interpretations prior to Phase 5F/5G |
| Follows | Phase 5F (Pyodide COSMOLOGY runtime) |
| COSMOLOGY / CALENDAR code | **Not modified by this document** |

---

## 0. Terminology (non-negotiable)

These names are **distinct layers**. Do not conflate them in code, docs, APIs, or UI copy.

| Symbol | What it is | What it is not |
|--------|------------|----------------|
| **COSMOLOGY** | Canonical scientific engine; authority for **physical time** and celestial state | A UI, a transport layer, or a calendar |
| **CALENDAR** | Computational codebase that generates calendar artifacts and computes **AST date** from Mayan Atomic time `t` | Owner of physical time, UTC authority, or ephemeris |
| **Calendar** | Consumer UI that renders the calendar artifact and displays AST time **supplied by CALENDAR** | A computation layer |
| **OBSERVATORY** | Consumer UI that renders live COSMOLOGY state and AST information **supplied by CALENDAR** | An AST or ephemeris engine |

**Mayan Atomic Time** (`t`, `mayan_atomic_s`) — continuous seconds since the **Mayan Atomic Epoch** (`2012-12-21 11:11:37 UTC`). This is the single physical time substrate.

**AST time** — symbolic Aevaran calendar projection at instant `t`:

- **AST date** — day / month / year components (computed by CALENDAR)
- **AST clock** — presentation of the same instant `t` on the Mayan Atomic axis (formatted by consumer UI; not a separate time authority)

---

## 1. Canonical architecture

One physical time substrate. Two deterministic projections. Two consumer interfaces.

```
                COSMOLOGY
         (Canonical Scientific Engine)
                    │
        Defines Mayan Atomic Time (t)
                    │
        ┌───────────┴───────────┐
        │                       │
        ▼                       ▼
     CALENDAR              OBSERVATORY
 (Computational Layer)       (Consumer UI)
        │
        ▼
    Calendar (UI)
```

This is **not** two independent time systems.

---

## 2. Authority ownership

### COSMOLOGY

COSMOLOGY is the **only** authority for continuous physical time.

| Owns | Does not own |
|------|----------------|
| Mayan Atomic Epoch definition | AST day/month/year semantics |
| Mayan Atomic time `t` | Calendar artifact layout |
| UTC / TAI / TT / TDB derivation from `t` | Event graph synthesis |
| All astronomical / orbital state | UI presentation |

**Implementation reference (read-only):**

- Epoch anchor: `COSMOLOGY/utils/constants.py` → `MAYAN_EPOCH`
- Atomic clock: `COSMOLOGY/time/atomic_time.py` → `mayan_seconds_since_epoch`, `mayan_epoch_to_datetime`
- Scale bundle: `COSMOLOGY/time/scales.py` → `compute_time_scales(t_atomic)`
- State at `t`: `COSMOLOGY/core/engine.py` → `CosmicEngine.compute_state(t)`

No other subsystem may redefine or recompute physical chronology or ephemeris.

### CALENDAR

CALENDAR is the computational calendar engine. It **does not own physical time**.

| Consumes | Produces |
|----------|----------|
| Mayan Atomic time `t` | AST date (day, month, year) |
| Pre-built event graphs / artifact indices | Calendar state / snapshots |
| | Artifact panels for Calendar UI |

| Never computes |
|----------------|
| UTC (as authority) |
| Planetary / orbital / astronomical state |
| Ephemeris time scales |

**Canonical relation:**

```text
AST_date = CALENDAR(t)
```

**Implementation reference (read-only):**

- Public query surface: `CALENDAR/api/CalendarQueryAPI.py` → `ast_calendar_at(mayan_atomic_s)`
- AST resolution (live): `CALENDAR/api/ast_calendar.py` → `resolve_ast_calendar_live`
- AST resolution (artifact): `CALENDAR/api/ast_calendar.py` → `resolve_ast_calendar_frozen`
- Runtime singleton: `CALENDAR/runtime/calendar_service.py` → `get_calendar_api()`

CALENDAR obtains “now” in Python paths via `mayan_seconds_since_epoch(datetime.now(utc))` — i.e. it **imports** COSMOLOGY’s atomic conversion, it does not define a competing epoch.

### Calendar (UI)

Calendar is a **consumer only**.

| Receives | Performs |
|----------|----------|
| Artifact panel data (WASM replay or API) | Render |
| AST date via `calendar.ast` at supplied `t` | Display |

**Must never:** compute AST, derive UTC authority, or call ephemeris.

**Current wiring (read-only):** `CalendarScreen` → `getCalendar()` (`calendar.now`) → `fetchAstCalendarAt(t)` (`calendar.ast`).

### OBSERVATORY

OBSERVATORY is a **consumer**.

| Displays | Must never |
|----------|------------|
| Live COSMOLOGY state at `t` | Compute AST independently |
| AST date supplied by CALENDAR | Derive calendar semantics from ephemeris |
| AST clock formatted from `ast_mayan_atomic_s` (= `t`) | Maintain a separate “Observatory time” |

**Current wiring (read-only):** `getCosmologyLive` → `cosmology.live`; UI reads `ast_oracle_calendar` and formats clock via `observatoryAstTime.ts`.

---

## 3. Canonical time flow

Time flows in **one direction**. No reverse flow. Consumers do not reinterpret authority.

```text
COSMOLOGY
    │
    │  Mayan Atomic Time (t)
    ▼
CALENDAR
    │
    │  AST date (+ calendar state)
    │
    ┌┴──────────────┐
    ▼               ▼
Calendar UI    Observatory
```

**Clock display:** Both consumers may format **the same** `t` for sub-day display. That is presentation, not a second time authority.

---

## 4. Runtime invariants

| ID | Invariant |
|----|-----------|
| **I1** | COSMOLOGY is the sole authority for Mayan Atomic time. No duplicate scientific implementations. |
| **I2** | CALENDAR is a pure function of Mayan Atomic time for AST date: `AST = CALENDAR(t)`. |
| **I3** | Calendar UI never computes AST; it renders AST supplied at explicit `t`. |
| **I4** | OBSERVATORY never computes AST; it displays AST supplied by CALENDAR while rendering COSMOLOGY live state. |
| **I5** | Every runtime layer observes the **same** Mayan Atomic instant per user action / refresh tick. No separate Calendar time, Observatory time, or duplicated AST engines. |

---

## 5. Execution substrate (Phase 5F baseline)

| Layer | Role | Executes |
|-------|------|----------|
| **Pyodide** | Canonical Python runtime | COSMOLOGY (`CosmologyAPI`) |
| **WASM** | Transport + artifact replay | CALENDAR artifact ops (`calendar.*`) |
| **TypeScript transport** | Dispatch | `cosmology.*` → Pyodide; `calendar.*` → WASM |

Pyodide is **not** another scientific engine. WASM is **not** another scientific engine.

**Phase 5G target (not yet fully enforced):** Pyodide may also execute the CALENDAR computational layer in dev/reference parity. Production Calendar/Observatory AST today is served by **WASM artifact replay** of precomputed CALENDAR output, which is consistent with I2 when the artifact was generated from the same `t` axis.

---

## 6. WASM responsibilities

WASM remains transport and platform integration:

- Artifact load / replay (`calendar_v1-1-1` pack)
- Contract serialization (`engine_query`)
- Live `t` bridge for `calendar.now` when params omit `t`
- Platform FFI (`orae_host_utc_unix_ms` → derive `t` for calendar ops)

WASM **must not** become an independent ephemeris or CALENDAR synthesis engine in production.

**Known transport duplication (audit finding):** `wasm/src/engine_time.rs` repeats the Mayan-epoch offset formula for live `calendar.now`. This is transport convenience, not a competing scientific definition — but I1 prefers that even this eventually calls COSMOLOGY-derived `t` or receives `t` from the transport layer keyed to the same epoch constant.

---

## 7. Semantic drift correction — epoch naming

| Term | Status |
|------|--------|
| **Mayan Atomic Epoch** | **Canonical** name for `t = 0` |
| **Mayan Atomic Time** | **Canonical** name for `t` / `mayan_atomic_s` |
| `ORAE_AEVARA` (as epoch identifier) | **Deprecated** — historical / migration alias only |
| `oracle_epoch` (in `COSMOLOGY/reference/epochs.py`) | Descriptive registry id — align docs to “Mayan Atomic Epoch” |

Migration rule: new APIs, metadata, and user-facing strings use **Mayan Atomic Epoch / Mayan Atomic Time**. Keep legacy aliases only where wire compatibility requires (e.g. transitional `epoch` JSON fields from Phase 5F).

---

## 8. Regression rules (permanent)

Future changes **must never** introduce:

- Duplicated Mayan Atomic / UTC / ephemeris computation outside COSMOLOGY
- Duplicated AST date computation outside CALENDAR (including in OBSERVATORY or Calendar UI)
- Calendar-derived UTC authority
- Observatory-derived AST semantics
- Alternative epoch definitions

Architecture remains:

```text
One physical time authority (COSMOLOGY)
        ↓
One symbolic calendar interpretation (CALENDAR)
        ↓
Two consumer interfaces (Calendar UI, OBSERVATORY)
```

---

## 9. Read-only implementation audit (Phase 5G)

*Audit date: 2026-07-05. No COSMOLOGY or CALENDAR code was modified.*

### 9.1 Mayan Atomic in COSMOLOGY — **CONFORMANT**

| Check | Finding |
|-------|---------|
| Epoch anchor | `MAYAN_EPOCH = 2012-12-21 11:11:37 UTC` in `COSMOLOGY/utils/constants.py` |
| `t` from UTC | `mayan_seconds_since_epoch()` in `COSMOLOGY/time/atomic_time.py` |
| `t` → scales | `compute_time_scales(t_atomic)` derives UTC/TAI/TT/TDB/JD |
| Engine input | `CosmicEngine.compute_state(t)` — all ephemeris keyed to `t` |
| Registry label | `MAYAN_EPOCH_REF.id = "oracle_epoch"`, label `"Mayan Epoch"` in `COSMOLOGY/reference/epochs.py` |

**Verdict:** Mayan Atomic is already correctly centralized in COSMOLOGY. **Do not edit.**

### 9.2 AST computation in CALENDAR — **CONFORMANT**

AST **date** (day/month/year) is computed in CALENDAR, always from `mayan_atomic_s`:

| Path | Entry | Mechanism |
|------|-------|-----------|
| Live | `resolve_ast_calendar_live` | Indexer lookup: `calendar_day_containing` + `calendar_solar_year_index_at` + zodiac sign → month |
| Artifact | `resolve_ast_calendar_frozen` | Frozen temporal index + month-panel cell at `t` |
| API | `CalendarQueryAPI.ast_calendar_at(t)` | Delegates to panel provider (live or artifact) |
| Engine op | `engine/calendar.py` → `get_ast_calendar_at` | Wraps API; used by `calendar.ast` in Python host |

AST **clock** is **not** computed in CALENDAR. Sub-day display is formatting of the same `t` (Observatory: `formatAstClock(mayanAtomicS)` in `observatoryAstTime.ts`).

**Verdict:** `AST_date = CALENDAR(t)` holds in Python and in WASM artifact replay. **Do not edit yet.**

### 9.3 Consumer compliance

| Consumer | AST date source | `t` source | Compliance |
|----------|-----------------|------------|------------|
| **Calendar UI** | `fetchAstCalendarAt(mayan_atomic_s)` → WASM `calendar.ast` | `calendar.now` → WASM | **I3 compliant** — no local AST math |
| **OBSERVATORY (Python / host path)** | `ast_oracle_calendar` embedded in `cosmology.live` via `ast_oracle_time.py` → `get_calendar_api().ast_calendar_at(t)` | Same `t` as `DirectMetrics.t` in pipeline | **I4 compliant** on host — AST comes from CALENDAR, not ephemeris |
| **OBSERVATORY (Phase 5F Pyodide path)** | `ast_oracle_calendar` often **null** (CALENDAR excluded from Pyodide bundle; resolver returns `None` on `ImportError`) | `ast_mayan_atomic_s` still populated from COSMOLOGY | **Gap vs I4/I5** — AST date missing until WASM `calendar.ast` snapshot is injected at transport layer |
| **UI clock formatting** | N/A (presentation) | `ast_mayan_atomic_s` from cosmology snapshot | **Acceptable** — formats `t`, does not compute calendar semantics |

### 9.4 Cross-layer coupling (documented, not forbidden)

`COSMOLOGY/output/view_model/ast_oracle_time.py` is a **presentation bridge**: at `cosmology.live` build time it calls CALENDAR for AST date at the same `t`. This does not violate I1 (COSMOLOGY still owns `t`) but bundles two projections in one response. Phase 5G allows OBSERVATORY to receive AST from CALENDAR; the preferred production shape is explicit:

```text
t ← COSMOLOGY
AST ← CALENDAR(t)   (via calendar.ast or injected resolver)
COSMOLOGY state ← COSMOLOGY(t)
```

### 9.5 WASM calendar AST replay — **CONFORMANT with artifact model**

`wasm/src/calendar_artifact.rs` → `resolve_ast_calendar_frozen` mirrors Python `resolve_ast_calendar_frozen`. `calendar.ast` performs lookup only — no ephemeris.

### 9.6 Drift register (for future phases)

| Item | Severity | Notes |
|------|----------|-------|
| `EPOCH_ID = "ORAE_AEVARA"` in `COSMOLOGY/public/api.py` / `wasm/pyodide_bridge/types.ts` | Naming | Rename to Mayan Atomic Epoch alias per §7 |
| WASM `engine_time.rs` live-`t` formula | Transport | Parallel epoch math; same constants, not COSMOLOGY-call |
| Pyodide bundle excludes CALENDAR | Runtime gap | Observatory AST date null in Pyodide-only `cosmology.live` |
| `ARCHITECTURE_LOCK.md` § “They do not interact semantically” | Doc conflict | Superseded by this contract: they interact **only** via `t`, not via shared physics |
| `AstroApp/src/core/time/systemClock.ts` | Presentation | UI epoch ms for formatting; documented as non-authoritative |

---

## 10. Contract certification matrix

| Rule | CPython reference | WASM calendar | Pyodide COSMOLOGY | Calendar UI | Observatory UI |
|------|-------------------|---------------|-------------------|-------------|----------------|
| I1 — COSMOLOGY owns `t` | ✅ | ⚠️ transport duplicate for live now | ✅ | ✅ consumes `mayan_atomic_s` | ✅ via `ast_mayan_atomic_s` |
| I2 — AST = CALENDAR(t) | ✅ | ✅ artifact replay | N/A (CALENDAR not in bundle) | ✅ | ⚠️ host yes / Pyodide gap |
| I3 — Calendar UI no AST compute | ✅ | ✅ | — | ✅ | — |
| I4 — Observatory no AST compute | ✅ | — | ⚠️ null AST unless injected | — | ✅ UI formats only |
| I5 — Same instant | ✅ when single `t` threaded | ✅ when `calendar.ast(t)` uses same `t` | ⚠️ partial until AST injection | ✅ explicit `t` pass-through | ⚠️ Pyodide path |

---

## 11. Related documents

| Document | Relationship |
|----------|--------------|
| `docs/archive/TIME_SYSTEMS.md` | COSMOLOGY scale hierarchy (still valid) |
| `docs/archive/TIME_MODEL_AUDIT.md` | CALENDAR atomic-axis audit (still valid) |
| `docs/calendar/CALENDAR_PHASE18D4A_AST_BOUNDARY_AUDIT.md` | Observatory AST bridge forensics |
| `docs/architecture/ARCHITECTURE_LOCK.md` | Partially superseded where it denies CALENDAR↔COSMOLOGY interaction; **time handoff via `t` is now explicit** |
| Phase 5F implementation | Pyodide COSMOLOGY + WASM calendar transport |

---

**End of Phase 5G Temporal Contract**
