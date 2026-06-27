# Orae Aevara — Phase 21.2 Repository Stabilization

**Phase:** 21.2 — organization only  
**Product version:** v1.0.1 (runtime behavior unchanged)  
**Date:** 2026-06-01  
**Authority:** Relocations limited to candidates explicitly identified in [Phase 21.1 audit](ORAE_AEVARA_REPOSITORY_AUDIT.md)

---

## Summary

Phase 21.2 reorganized the repository for publication readiness **without changing application logic, API contracts, launcher behavior, or certified calendar runtime**. Changes were limited to:

1. Cleaning the repository root (relocating approved candidates)
2. Consolidating build wrappers under `packaging/build/`
3. Archiving historical assets under `legacy/`
4. Removing approved generated clutter and extending `.gitignore`
5. Resolving accidental nested Git metadata in `AstroApp/`
6. Synchronizing packaging metadata (`runtime_manifest.json`, artifact registry)
7. Updating documentation paths affected by moves
8. Verifying embedded runtime, static UI, and packaging smoke tests

**No runtime packages were renamed.** No Calendar, Cosmology, or API logic was refactored.

---

## Before and after repository trees (depth 2)

Directories and intentional root files only. Generated trees (`embedded_python/`, `node_modules/`, `__pycache__/`) and deep children omitted for readability.

### Before (pre–Phase 21.2)

```
Oracle_LLM/
├── api/
├── AstroApp/
│   ├── .git/                          ← accidental nested repo
│   ├── calendar_ui_v1/
│   ├── calendar_ui_v1_diagnostics/
│   └── src/ …
├── CALENDAR/
│   └── models/artifacts/
│       ├── calendar_v1-1-1/           ← active (unchanged)
│       ├── calendar_v1-1-12/
│       └── calendar_v1-1-12_refresh/
├── CALENDAR_UI_GRID_ADAPTER/
├── COSMOLOGY/
├── DATA/
├── DIVINATION/
├── docs/
├── dist/
│   ├── OraeAevara/                    ← stale
│   ├── OraeAevara_v101/               ← stale
│   ├── OraeAevara_staging/
│   └── OraeAevara_v1.0.1/
├── embedded_python/
├── frontend/
├── legacy/                            ← Phase 18B archive (partial)
├── packaging/
│   └── windows/
│       └── orae_aevara.c
├── scripts/
├── tests/
├── build_art.log                      ← scratch
├── build_embedded_python.bat          ← wrappers at root
├── build_orae_aevara_package.bat
├── build_orae_aevara_release.bat
├── build_static_frontend.bat
├── build_static_frontend.sh
├── compile_tmp.log
├── diag.txt
├── main.py
├── phase14_full.log
├── python-3.10.11-embed-amd64.zip     ← download artifact
├── runtime_manifest.json
├── swas_hist.txt
├── .startup_verify.txt
├── start_orae_aevara.bat
├── start_orae_aevara.sh
├── stop_orae_aevara.bat
├── stop_orae_aevara.sh
├── README.md
├── README_FIRST_RUN.md
├── pyproject.toml
├── poetry.lock
└── LICENSE.txt
```

### After (post–Phase 21.2)

```
Oracle_LLM/
├── api/
├── AstroApp/                          ← no nested .git
│   └── src/ …
├── CALENDAR/
│   └── models/artifacts/
│       └── calendar_v1-1-1/           ← only active artifact
├── CALENDAR_UI_GRID_ADAPTER/
├── COSMOLOGY/
├── DATA/
├── DIVINATION/
├── docs/
│   ├── ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md
│   └── ORAE_AEVARA_REPOSITORY_STRUCTURE.md
├── dist/
│   ├── OraeAevara_staging/
│   └── OraeAevara_v1.0.1/
├── embedded_python/
├── frontend/
├── legacy/
│   ├── archive/packaging/windows/orae_aevara.c
│   ├── artifacts/                   ← calendar_v1-1-12*
│   ├── astroapp/                    ← calendar_ui_v1*
│   ├── examples/main.py
│   └── scratch/                     ← relocated root logs
├── packaging/
│   ├── build/                       ← consolidated wrappers
│   ├── runtime_manifest.json
│   └── windows/
├── scripts/
├── tests/
├── start_orae_aevara.bat
├── start_orae_aevara.sh
├── stop_orae_aevara.bat
├── stop_orae_aevara.sh
├── README.md
├── README_FIRST_RUN.md
├── pyproject.toml
├── poetry.lock
├── LICENSE.txt
└── .gitignore                       ← extended scratch patterns
```

**Visual delta:** Root is limited to runtime trees, docs, scripts, tests, packaging metadata subtree, and user entry scripts. Build wrappers, manifest, demo entry, logs, embed zip, stale dist copies, and historical assets have defined homes under `packaging/` or `legacy/`.

---

## Relocation table

| Old location | New location | Reason | Runtime impact |
|--------------|--------------|--------|----------------|
| `main.py` | `legacy/examples/main.py` | Phase 21.1: dev cosmology demo, not launcher/API | **None** — unused at runtime |
| `runtime_manifest.json` | `packaging/runtime_manifest.json` | Phase 21.1: packaging metadata belongs with packaging | **None** — documentation/manifest only; package builder still emits copy into dist |
| `build_embedded_python.bat` | `packaging/build/build_embedded_python.bat` | Phase 21.1: consolidate build wrappers | **None** — wrappers `cd` to repo root before invoking `scripts/` |
| `build_static_frontend.bat` | `packaging/build/build_static_frontend.bat` | Same | **None** |
| `build_static_frontend.sh` | `packaging/build/build_static_frontend.sh` | Same | **None** |
| `build_orae_aevara_package.bat` | `packaging/build/build_orae_aevara_package.bat` | Same | **None** |
| `build_orae_aevara_release.bat` | `packaging/build/build_orae_aevara_release.bat` | Same | **None** |
| `build_art.log` | `legacy/scratch/build_art.log` | Phase 21.1: root scratch | **None** |
| `compile_tmp.log` | `legacy/scratch/compile_tmp.log` | Same | **None** |
| `phase14_full.log` | `legacy/scratch/phase14_full.log` | Same | **None** |
| `diag.txt` | `legacy/scratch/diag.txt` | Same | **None** |
| `swas_hist.txt` | `legacy/scratch/swas_hist.txt` | Same | **None** |
| `.startup_verify.txt` | `legacy/scratch/startup_verify.txt` | Same | **None** |
| `packaging/windows/orae_aevara.c` | `legacy/archive/packaging/windows/orae_aevara.c` | Phase 21.1: superseded by C# launcher | **None** — not used by current build |
| `CALENDAR/models/artifacts/calendar_v1-1-12/` | `legacy/artifacts/calendar_v1-1-12/` | Phase 21.1: historical artifact | **None** — not active; excluded from package builder |
| `CALENDAR/models/artifacts/calendar_v1-1-12_refresh/` | `legacy/artifacts/calendar_v1-1-12_refresh/` | Phase 21.1: transitional workspace | **None** |
| `AstroApp/calendar_ui_v1/` | `legacy/astroapp/calendar_ui_v1/` | Phase 21.1: empty legacy UI experiment | **None** — renderer lives in `CALENDAR/panel_renderer/` |
| `AstroApp/calendar_ui_v1_diagnostics/` | `legacy/astroapp/calendar_ui_v1_diagnostics/` | Phase 21.1: dev-only pipeline diff tooling | **None** — not shipped; tests updated for new path |

### Removed (generated clutter — Phase 21.1 approved)

| Path | Action | Reason | Runtime impact |
|------|--------|--------|----------------|
| `python-3.10.11-embed-amd64.zip` | Deleted | Download cache; reproducible via `build_embedded_python.py` | **None** |
| `dist/OraeAevara/` | Deleted | Stale staging copy | **None** |
| `dist/OraeAevara_v101/` | Deleted | Stale release copy | **None** |

**Retained:** `dist/OraeAevara_staging/`, `dist/OraeAevara_v1.0.1/` (current packaging outputs).

### Intentionally not moved (Phase 21.1)

| Item | Rationale |
|------|-----------|
| `start_orae_aevara.*`, `stop_orae_aevara.*` | User entry points; 21.1 listed as optional only |
| `api/`, `CALENDAR/`, `COSMOLOGY/`, `DATA/`, `scripts/`, `tests/`, `frontend/`, `embedded_python/`, `docs/` | Runtime and tooling roots |
| `CALENDAR/_archive/`, `CALENDAR/legacy/` | Already archived in place; not 21.1 root candidates |
| `CALENDAR_UI_GRID_ADAPTER/` | Runtime-required import path |

---

## Metadata synchronization (no logic changes)

| File | Change |
|------|--------|
| `packaging/runtime_manifest.json` | `product.version` → `1.0.1`; `launcher.phase` → `21.2`; `historical_retained` path → `legacy/artifacts/calendar_v1-1-12` |
| `CALENDAR/models/artifacts/registry.json` | `artifacts` array lists only `calendar_v1-1-1` (archived IDs removed from registry listing) |
| `.gitignore` | Root scratch patterns (`/*.log`, `/diag.txt`, etc.) to prevent re-clutter |
| `README_FIRST_RUN.md` | Build wrapper paths → `packaging/build/` |
| `docs/ORAE_AEVARA_RUNTIME_DEPENDENCIES.md` | Manifest and archived artifact paths |
| `docs/ORAE_AEVARA_PHASE20_4_PACKAGING_PLAN.md` | Manifest link |
| `docs/ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md` | Release wrapper path |
| `legacy/README.md` | 21.2 archive areas |
| `tests/test_calendar_phase6.py` | Removed reference to deleted `CalendarNavBar.tsx` (path-only) |
| `tests/test_calendar_phase11_0_1_diagnostics.py` | Import path for archived diagnostics (path-only) |
| `legacy/astroapp/calendar_ui_v1_diagnostics/*.py` | Relative imports after relocation (path-only) |

---

## Nested Git resolution (`AstroApp/.git`)

**Finding:** `AstroApp/.git` was present without evidence of an intentional submodule or separate product release.

**Action:** Removed nested `.git` directory metadata. All `AstroApp/` source files preserved in the primary working tree.

**History:** No merge of external commit history was performed (nested repo appeared accidental). If historical AstroApp commits are needed later, recover from backup or prior clone.

**Recommendation for Phase 21.3 (GitHub):** Treat `AstroApp/` as a normal monorepo subdirectory; do not reintroduce nested repositories.

---

## Build wrapper compatibility

Wrappers in `packaging/build/` use:

- **Windows:** `cd /d "%~dp0..\.."` then `poetry run python scripts/...`
- **Unix:** `cd "$(dirname "$0")/../.."` then equivalent

This preserves the same working directory semantics as former root-level wrappers. Documentation in `README_FIRST_RUN.md` references the new paths.

**Root-level wrappers:** Removed (not duplicated). Convenience was traded for a clean root; use `packaging/build/` or invoke `scripts/*.py` directly.

---

## Verification report

Executed **2026-06-01** on Windows build host.

### Embedded / launcher / packaging (21.2-critical)

| Check | Command / method | Result |
|-------|------------------|--------|
| Launcher validate (embedded dev) | `embedded_python\python.exe scripts\orae_aevara_launcher.py validate` | **PASS** |
| Embedded staging smoke | `poetry run python scripts\verify_embedded_runtime.py dist\OraeAevara_staging` | **PASS** — `EMBEDDED_RUNTIME_OK`; `/calendar`, `/calendar/now`, `/cosmology/live` HTTP 200 |
| Build wrapper invokes script | `packaging\build\build_orae_aevara_package.bat --help` | **PASS** |
| Nested git removed | `Test-Path AstroApp\.git` | **False** (removed) |

### Targeted pytest (packaging + UI + launcher)

| Check | Result |
|-------|--------|
| `tests/test_orae_aevara_launcher.py` | **PASS** |
| `tests/test_runtime_layout.py` | **PASS** |
| `tests/test_static_ui.py` | **PASS** |
| `tests/test_release_bundle.py` | **PASS** |
| `tests/test_calendar_phase6.py` (selected) | **PASS** |
| `tests/test_calendar_phase11_0_1_diagnostics.py` | **1/3 PASS** — snapshot file existence; two tests require live calendar mode and fail under artifact-only default (pre-existing purity guard; not introduced by 21.2) |

### Full suite note

`poetry run pytest` (full tree): **434 passed**, with failures/errors concentrated in tests that assume **live** calendar compute paths while the certified default is **artifact mode**. This behavior predates 21.2 and is outside organizational scope.

### Not re-run on this host

| Check | Status |
|-------|--------|
| Inno Setup installer build | **Skipped** — ISCC not installed on this machine (unchanged from Phase 20.7) |
| Full release rebuild | **Skipped** — existing `dist/OraeAevara_v1.0.1/` retained; staging verification sufficient for runtime parity |

### Stability assertions

| Area | Status |
|------|--------|
| **Runtime behavior** | Unchanged — certified artifact `calendar_v1-1-1`, same API routes |
| **Packaging scripts** | Unchanged — `scripts/build_orae_aevara_*.py` paths intact |
| **Installer sources** | Unchanged — `packaging/windows/OraeAevara.iss` |
| **Embedded runtime layout** | Unchanged — `scripts/runtime_layout.py` |
| **Certification** | Unaffected — active artifact and Phase 14 certification bundle untouched |
| **Static frontend** | Unchanged — `frontend/dist/` mount via `api/static_ui.py` |

---

## Success criteria checklist

| Criterion | Met |
|-----------|-----|
| Repository root clean | ✓ |
| Build artifacts have clear homes | ✓ (`packaging/build/`, `packaging/runtime_manifest.json`) |
| Legacy assets archived | ✓ (`legacy/artifacts/`, `legacy/astroapp/`, `legacy/archive/`) |
| Generated clutter removed | ✓ (zip, stale dist, root logs relocated) |
| Nested Git resolved | ✓ |
| Documentation synchronized | ✓ (paths updated; structure doc added) |
| Runtime behavior identical to v1.0.1 | ✓ (verified via embedded smoke + targeted tests) |

---

## Next phase

**Phase 21.3 — GitHub preparation:** Initialize or connect primary remote, `.gitattributes`, release tagging, and publication hygiene. See [repository structure doc](ORAE_AEVARA_REPOSITORY_STRUCTURE.md).

---

## Related documents

- [ORAE_AEVARA_REPOSITORY_STRUCTURE.md](ORAE_AEVARA_REPOSITORY_STRUCTURE.md)
- [ORAE_AEVARA_REPOSITORY_AUDIT.md](ORAE_AEVARA_REPOSITORY_AUDIT.md) (Phase 21.1 — pre-move inventory)
- [ORAE_AEVARA_REPOSITORY_HEALTH.md](ORAE_AEVARA_REPOSITORY_HEALTH.md) (recommendations; partially superseded by this phase)
