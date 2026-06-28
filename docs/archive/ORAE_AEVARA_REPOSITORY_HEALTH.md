# Orae Aevara — Repository Health Report (Phase 21.1)

> **Note:** Phase 21.2 (2026-06-01) implemented many recommendations below. For current layout and verification, see [`ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md`](ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md) and [`ORAE_AEVARA_REPOSITORY_STRUCTURE.md`](ORAE_AEVARA_REPOSITORY_STRUCTURE.md).

**Date:** 2026-06-01  
**Phase:** 21.1 — documentation only  
**Product version:** v1.0.1  
**Assessment:** **Good** — production runtime is sound; repository organization has expected pre-publication debt.

No files were modified, moved, renamed, or deleted in this phase.

---

## 1. Metric summary

| Metric | Count | Notes |
|--------|-------|-------|
| **Runtime directories (top-level)** | 6 | `api`, `CALENDAR`, `COSMOLOGY`, `DATA`, `CALENDAR_UI_GRID_ADAPTER`, `frontend/` |
| **Development directories (top-level)** | 4 | `AstroApp`, `scripts`, `tests`, `DIVINATION` |
| **Documentation directories** | 1 | `docs/` (36 markdown files) |
| **Build / packaging directories** | 1 | `packaging/` (+ 5 root `build_*.bat` wrappers) |
| **Legacy / archive areas** | 9 | See §4 |
| **Generated directories (top-level)** | 3 | `dist/`, `embedded_python/`, `frontend/dist/` |
| **Generated local/hidden** | 3 | `.venv/`, `.pytest_cache/`, `.orae_aevara/` |
| **Root-level files** | 24 | 12 relocation candidates |
| **Potential cleanup candidates** | 23 | Logs, stale dist copies, empty scratch files, nested git |
| **Potential archive candidates** | 9 | Historical artifacts, legacy subtrees, deprecated stubs |
| **Broken references** | 2 | See §6 |
| **Duplicate assets** | 3 | See §7 |
| **Certification test files** | 82 | `tests/test_*.py` |

---

## 2. Overall organization assessment

### Strengths

| Area | Assessment |
|------|------------|
| **Runtime separation** | Clear split between `api/`, `CALENDAR/`, `COSMOLOGY/`, `DATA/` and packaged `frontend/dist/` |
| **Packaging maturity** | Phase 20.5–20.7 pipeline produces embedded, static, portable, and installer-ready artifacts |
| **Certification** | Large `tests/` suite with phase-named coverage; artifact `calendar_v1-1-1` promoted and documented |
| **Documentation** | Active `docs/` plus intentional `legacy/` archive with `DATA/paths.py` compatibility |
| **Release hygiene** | `LICENSE.txt`, release notes, SHA256SUMS generation, signing prep documented |
| **Launcher** | Single orchestrator (`scripts/orae_aevara_launcher.py`) with layout detection for dev vs package |

### Pre-publication debt (expected)

| Area | Assessment |
|------|------------|
| **Repository root clutter** | Build wrappers, logs, and empty diagnostic files at root |
| **Generated artifacts in tree** | `embedded_python/`, `dist/`, `python-*.zip` present locally (gitignored but on disk) |
| **Nested git in AstroApp** | `.git/` inside `AstroApp/` — complicates monorepo publication |
| **Stale manifests** | `runtime_manifest.json` product version `1.0.0` vs release `1.0.1` |
| **Historical artifacts on disk** | `calendar_v1-1-12` retained alongside active `calendar_v1-1-1` |
| **README vs product name** | Root `README.md` still leads with "Aevara" / `Oracle_LLM` developer framing |

**Overall repository health: Good** — suitable for Phase 21.2 targeted cleanup using only audit-identified candidates.

---

## 3. Runtime health (v1.0.1 integrity)

| Check | Status |
|-------|--------|
| Certified artifact present | ✓ `calendar_v1-1-1` |
| Registry pointer | ✓ `current: calendar_v1-1-1` |
| Static frontend export | ✓ `frontend/dist/` |
| Embedded Python build | ✓ `embedded_python/` (local) |
| Portable release verification | ✓ Documented PASS (Phase 20.7) |
| API / UI / calendar / cosmology unchanged | ✓ Audit-only phase |

---

## 4. Legacy and archive inventory (summary)

| # | Location | Archive recommendation |
|---|----------|-------------------------|
| 1 | `legacy/` | Keep — permanent phase/audit archive |
| 2 | `CALENDAR/_archive/` | Keep — referenced by certification tests |
| 3 | `CALENDAR/legacy/` | Review in 21.2 |
| 4 | `CALENDAR/models/artifacts/calendar_v1-1-12/` | Relocate to `legacy/artifacts/` |
| 5 | `CALENDAR/models/artifacts/calendar_v1-1-12_refresh/` | Remove or archive after confirm |
| 6 | `AstroApp/calendar_ui_v1_diagnostics/` | Archive — dev tooling |
| 7 | `AstroApp/calendar_ui_v1/` | Archive — empty legacy |
| 8 | `packaging/windows/orae_aevara.c` | Archive — superseded by C# launcher |
| 9 | `main.py` (root) | Relocate to `legacy/` or `examples/` |

---

## 5. Root relocation candidates (Phase 21.2 only)

**Rule:** Move only items identified here.

| Priority | Item | Suggested destination |
|----------|------|----------------------|
| High | `build_*.bat`, `build_*.sh` | `packaging/` or `scripts/` |
| High | `*.log`, `diag.txt`, `swas_hist.txt`, `compile_tmp.log`, `.startup_verify.txt` | `legacy/scratch/` or delete |
| High | `python-3.10.11-embed-amd64.zip` | Build cache outside repo |
| Medium | `main.py` | `legacy/examples/` |
| Medium | `runtime_manifest.json` | `packaging/` (optional) |
| Low | `start_orae_aevara.*`, `stop_orae_aevara.*` | `packaging/` (optional) |

**Total root relocation candidates:** 17 (12 files + 5 build wrappers)

---

## 6. Broken references

| # | Location | Issue | Severity |
|---|----------|-------|----------|
| 1 | `tests/test_calendar_phase6.py` | References missing `AstroApp/.../CalendarNavBar.tsx` | Test failure — pre-existing |
| 2 | `runtime_manifest.json` | `product.version: 1.0.0` vs release `1.0.1` | Documentation drift — non-runtime |

**Broken import/runtime references:** 0 (application runs correctly)

---

## 7. Duplicate assets

| Asset | Locations | Action for 21.2 |
|-------|-----------|-------------------|
| Application icon | `AstroApp/assets/images/icon.png`, `packaging/windows/OraeAevara.ico`, `frontend/dist/favicon.ico` | Expected — source / Windows / web roles |
| Calendar artifact | `CALENDAR/models/artifacts/calendar_v1-1-1/`, `dist/.../artifacts/` mirror | Expected — source vs package mirror |
| Stale package trees | `dist/OraeAevara_v101/`, `dist/OraeAevara/`, `dist/OraeAevara_staging/` | Cleanup — keep latest staging + release only |

---

## 8. Potential cleanup candidates (23)

| Category | Items |
|----------|-------|
| Root logs/scratch (6) | `build_art.log`, `compile_tmp.log`, `phase14_full.log`, `diag.txt`, `swas_hist.txt`, `.startup_verify.txt` |
| Stale dist copies (3) | `dist/OraeAevara/`, `dist/OraeAevara_v101/`, partial rebuild artifacts |
| Build cache (1) | `python-3.10.11-embed-amd64.zip` |
| Generated locals (3) | `.pytest_cache/`, `.orae_aevara/`, optional `.venv/` documentation |
| AstroApp generated (2) | `node_modules/`, `.expo/` (regenerated, should not publish) |
| Nested repository (1) | `AstroApp/.git/` |
| Empty legacy folders (2) | `AstroApp/calendar_ui_v1/`, `legacy/stray/` |
| Superseded source (1) | `packaging/windows/orae_aevara.c` |
| Demo entry (1) | `main.py` |
| Historical artifact (2) | `calendar_v1-1-12`, `calendar_v1-1-12_refresh` |
| Build wrapper clutter (5) | Root `build_*.bat` (consolidate) |

---

## 9. Security and publication readiness

| Topic | Status |
|-------|--------|
| Secrets in repo | `AstroApp/.env` exists — verify not committed; contains dev API URL |
| Code signing | Not applied (documented in `ORAE_AEVARA_CODE_SIGNING.md`) |
| License file | `LICENSE.txt` present for distribution |
| Telemetry | None in runtime or installer |
| Third-party bundles | Python deps locked; Node deps in `AstroApp/package-lock.json` |

---

## 10. Recommended Phase 21.2 sequence

1. Remove or relocate **root scratch files** and **stale `dist/` copies** (identified above only).
2. Resolve **`AstroApp/.git/`** nested repository before public GitHub push.
3. Archive **`calendar_v1-1-12`** to `legacy/artifacts/` after registry confirmation.
4. Consolidate **build wrappers** under `packaging/`.
5. Update **`runtime_manifest.json`** version to `1.0.1` (metadata only).
6. Fix **`test_calendar_phase6.py`** CalendarNavBar reference or skip with documented reason.
7. Do **not** move runtime source trees (`api/`, `CALENDAR/`, `COSMOLOGY/`) without explicit new audit.

---

## 11. Version integrity statement

Orae Aevara remains functionally identical to **v1.0.1**. Phase 21.1 made **zero** changes to runtime behavior, packaging outputs, APIs, UI, cosmology, calendar, certification status, or build scripts.

---

## Related documents

- [`ORAE_AEVARA_REPOSITORY_AUDIT.md`](ORAE_AEVARA_REPOSITORY_AUDIT.md) — full inventory tables
- [`ORAE_AEVARA_REPOSITORY_DEPENDENCY_MAP.md`](ORAE_AEVARA_REPOSITORY_DEPENDENCY_MAP.md) — dependency graphs
- [`ORAE_AEVARA_v1_0_1_RELEASE.md`](ORAE_AEVARA_v1_0_1_RELEASE.md) — release notes
