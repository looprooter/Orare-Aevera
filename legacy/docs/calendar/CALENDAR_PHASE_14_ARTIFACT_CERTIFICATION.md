# CALENDAR Phase 14 — Live Engine vs Artifact Certification

**Status:** Validation phase (read-only; no SWAS/indexer/projection/provider behavior changes)

---

## Purpose

Phase 14 proves that frozen calendar artifacts produce **identical** outputs to the live compilation engine for every supported calendar query.

Artifacts exist so production can serve pre-compiled month panels (O(1) disk lookup) without re-running SWAS, panel projection, or ECL at request time. Certification is the gate that makes this safe: `artifact == live`.

---

## Live vs Artifact

| Mode | Provider | Authority path |
|------|----------|----------------|
| `live` | `MemoryCacheBackend` | Graphs → indexer cache → compiled SWAS/ECL → `build_month_panel` |
| `artifact` | `ArtifactDiskBackend` | Frozen `calendar_vX-Y-Z` bundle (manifest + month panel JSON) |

Both modes share the same `CalendarVersion` identity (`calendar_v1-1-12` = cosmology 1, `event_graph_v1-1`, engine 12).

Factory entry point:

```python
from CALENDAR.provider import create_calendar_provider

live = create_calendar_provider(mode="live")
artifact = create_calendar_provider(mode="artifact")
```

`CalendarQueryAPI` delegates to whichever provider is selected (`ORACLE_CALENDAR_MODE` or explicit `provider=`).

---

## Certification Process

**Module:** `CALENDAR/validation/phase14_artifact_certification.py`

**Command:**

```bash
python -m CALENDAR.validation.phase14_artifact_certification
```

### Steps

1. **Identity verification (Phase 14.3)**  
   `CalendarVersion`, `artifact_id`, `event_graph_id`, calendar engine version, provider `source_kind`, and manifest axes must agree.

2. **Global structure comparison (Phase 14.2)**  
   Live compiled cache vs reference compile from artifact indexer cache:
   - SWAS week model (`compare_swas_rows`)
   - Panel projection map (`compare_panel_projection`)
   - ECL projection (`compare_ecl_projection`)
   - API `registry_summary` (canonical fields only)

3. **Full coverage sweep (Phase 14.5)**  
   Every zodiac window `0 .. N-1` — no sampling:
   - `compare_month_panel`
   - `compare_grid_output`
   - `CalendarQueryAPI.month_panel` parity
   - SHA256 hash of `serialize_month_panel()` for live vs artifact (Phase 14.4)

4. **Report**  
   `CertificationReport` + `Phase14CoverageReport` with windows tested, mismatch categories, runtime stats, and pass/fail verdict.

Success prints:

```
PHASE 14 CERTIFICATION PASSED
```

---

## Structural Equality

Comparisons are **exact** — no tolerance, no fuzzy matching.

Allowed normalization:

- Deterministic dataclass / dict serialization (`serialize_month_panel`, `serialize_swas_model`, etc.)
- Sorted keys for stable JSON (`sort_keys=True`)

Forbidden:

- Float tolerance
- “Close enough” equality
- Object identity (`is`)

---

## Hash Certification

`serialize_month_panel()` produces a canonical document. `sha256_hex()` hashes the canonical JSON.

Per window:

- `live_hash` — live provider output
- `artifact_hash` — artifact provider output

Certification requires `live_hash == artifact_hash` for every window. This is the strongest proof of equivalence.

---

## Failure Modes

| Category | Meaning |
|----------|---------|
| `identity_mismatch` | Version/manifest/provider/compiled_cache_key disagreement |
| `missing_artifact_panel` | Artifact bundle lacks a month panel for a zodiac window |
| `hash_mismatch` | Canonical month panel hash differs |
| `month_panel_mismatch` | Full panel document differs |
| `grid_mismatch` | Grid row/cell structure differs |
| `swas_mismatch` | SWAS week assignments differ |
| `panel_projection_mismatch` | Panel membership / overflow flags differ |
| `ecl_mismatch` | Edge fragment lattice differs |
| `api_response_mismatch` | `CalendarQueryAPI` response differs |

Any failure → `PHASE 14 CERTIFICATION FAILED` with window index and category.

---

## Regression Gate

**Tests:** `tests/test_calendar_phase14_artifact_certification.py`

Permanent checks:

- Identity verification passes
- Sample and full-sweep hashes match
- Global SWAS / projection / ECL structures match
- Full `run_phase14_artifact_certification()` returns `PASS`

---

## Future Artifact Versions

Lifecycle for `calendar_vX-Y-Z`:

1. Bump `CalendarVersion` axes (cosmology, event graph, calendar engine).
2. Build artifact: `python scripts/build_calendar_artifact.py`
3. Run Phase 14 certification against the new bundle.
4. Ship only when `artifact == live` for the full surface.

Each artifact is immutable once certified. A new engine or graph requires a new `calendar_v*` id and a new certification run.

---

## Non-Goals (Phase 14)

- No SWAS Rule B/C/D changes
- No indexer or projection algorithm changes
- No artifact schema changes
- No provider behavior changes
- No performance optimization

Phase 14 only **proves** correctness.
