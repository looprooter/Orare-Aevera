# Orae Aevara — Project Topology

**Phase CLEAN-18** · Repository structure map for Installer Pipeline V2 planning.

This document describes **where things live**, **what is source vs generated**, and **how build/runtime flows connect**. It does not replace [REPOSITORY_CONSTITUTION.md](REPOSITORY_CONSTITUTION.md) (governance).

Authoritative build graph: [BUILD_GRAPH.md](../development/BUILD_GRAPH.md). Quick map: [REPOSITORY_MAP.md](../../REPOSITORY_MAP.md).

---

## 1. Production build authority (post CLEAN-18)

**Active chain only** — no certification, rebaking, or installer assembly:

```
scripts/build/build_wasm_engine.py      → dist/artifacts/wasm/engine.wasm
scripts/build/stage_mobile_wasm.py      → AstroApp/assets/wasm/
scripts/build/build_static_frontend.py  → dist/artifacts/frontend/
scripts/build/build_tauri_release.py    → dist/artifacts/desktop/
```

Master orchestrator: `scripts/build/build_project.py` (root wrappers: `scripts/build_project.py`)

**Compat junctions** (not authoritative): `frontend/dist`, `dist/wasm`, `dist/desktop-tauri` → `dist/artifacts/*`

**Installer Pipeline V1 is RETIRED.** See `_archive/installer_pipeline_v1/V1_RETIREMENT.md`.

Invoking retired scripts raises `InstallerPipelineV1RetiredError` with archive pointer.

---

## 2. Top-level map

```
OraeAevara/
├── AstroApp/              UI source (Expo / React / TypeScript)
├── frontend/              Static export output (generated from AstroApp)
├── tauri/                 Desktop shell (Rust / Tauri)
├── wasm/                  WASM compiler crate (Rust → engine.wasm)
├── engine/                Python runtime facade (Contract v1)
├── CALENDAR/              Calendar mathematics (protected — do not refactor in cleanup)
├── COSMOLOGY/             Astronomical engine (protected)
├── buildlib/              Shared Python build utilities (active production)
├── release/               Compatibility shims → buildlib/ (CLEAN-17)
├── scripts/               build/ · audit/ · dev/ · archive/ (wrappers at root)
├── packaging/             Installer assets (legacy; V1 retired)
├── contract/              Frozen locks, release certificates, temporal state
├── tests/                 Pytest verification
├── docs/                  architecture/ · development/ · calendar/ · cosmology/ · archive/
├── legacy/                Frozen historical archive (never imported in production)
├── _archive/              CLEAN-phase archives (installer V1, CI reports, experimental builds)
└── dist/                  All build outputs (gitignored; CI reports in dist/ci/current/)
```

**Generated / local-only (not governed source):** `dist/`, `embedded_python/`, `logs/`, `.venv/`, `node_modules/`, `*/target/`, `__pycache__/`.

---

## 2. Canonical source locations

| Domain | Canonical path | Notes |
|--------|----------------|-------|
| UI logic | `AstroApp/src/` | Screens, components, runtime hooks |
| Calendar API (UI) | `AstroApp/src/lib/calendarApi.ts` | Calls `calendar.ast` via WASM |
| Install root (runtime) | `AstroApp/src/runtime/installRoot.ts` | Resolves `C:\Program Files\Orae Aevara` |
| Runtime identity | `AstroApp/src/platform/runtimeIdentity.ts` | FPR parity checks |
| WASM loader | `AstroApp/src/engine/wasmLoader.ts` | Single production WASM path |
| Calendar math | `CALENDAR/` | Artifact compiler, registry |
| Cosmology | `COSMOLOGY/` | Ephemeris, frames, live state |
| Engine facade | `engine/` | Contract v1 routing |
| WASM source | `wasm/src/` | Rust crate compiling to `engine.wasm` |
| Tauri shell | `tauri/src-tauri/src/` | Embeds frontend + launches WebView |
| Build library | `buildlib/` | WASM copy, hash utils, export lock, artifact scan |
| Build shims | `release/` | Backward-compat re-exports → `buildlib/` |
| Build scripts | `scripts/build/` | Thin CLI; delegate to `buildlib/` |
| Audit scripts | `scripts/audit/` | Forensics, CLEAN phases, validation |
| Dev scripts | `scripts/dev/` | Launcher, contract checks, icons |

---

## 3. Generated artifact locations

| Artifact | Path | Role |
|----------|------|------|
| Canonical WASM | `dist/artifacts/wasm/engine.wasm` | **Source of truth** for all mirrors |
| Static frontend | `dist/artifacts/frontend/` | Expo export; entry bundle |
| Mobile WASM staging | `AstroApp/assets/wasm/engine.wasm` | Mobile bundle input |
| Tauri binary | `tauri/src-tauri/target/release/orae-aevara.exe` | Pre-package binary |
| Desktop bundle | `dist/artifacts/desktop/` | Tauri staging tree |
| CI reports (current) | `dist/ci/current/` | Latest forensics and CLEAN reports |
| Packages (V2) | `dist/packages/installer/`, `dist/packages/portable/` | Reserved for distributables |

Only **one workspace copy** of `frontend/dist` is authoritative. Staging trees contain **byte-parity copies** for packaging.

---

## 4. Installer Pipeline V1 — RETIRED (archived)

**Was:** `scripts/build_windows_installer.py` and 9 release certification modules.

**Archived at:** `_archive/installer_pipeline_v1/`

V1 responsibilities (no longer in production authority):

- Frontend provenance (FPR) generation and rebaking
- Runtime identity writers
- Tauri embed certification (TER, embedded cert)
- Install manifest generation
- Installer sealing and package assembly
- Provenance gates
- Inno Setup Windows installer

**Runtime readers** in AstroApp (installRoot, validateInstallation, runtimeIdentity) are unchanged — only Python **writers** retired.

---

## 5. WASM flow (active)

```
wasm/ (Rust source)
    ↓ build_wasm_engine.py
dist/wasm/engine.wasm          ← certified (freeze lock SHA256)
    ↓ stage_mobile_wasm.py
AstroApp/assets/wasm/engine.wasm
    ↓ build_static_frontend.py (_stage_wasm_in_export)
frontend/dist/assets/wasm/engine.wasm
    ↓ build_orae_aevara_package.py / installer_assets.py
{staging}/wasm/engine.wasm     ← canonical runtime path in install
{staging}/frontend/dist/assets/wasm/engine.wasm
```

All mirrors must match `contract/freeze/contract.freeze.lock.json` WASM SHA256.

---

## 6. Frontend flow (active — no V1 certification)

```
AstroApp/src/ (TypeScript source)
    ↓ Expo static export (build_static_frontend.py)
frontend/dist/
    ├── index.html, calendar.html, observatory.html
    ├── _expo/static/js/web/entry-<hash>.js
    └── assets/wasm/engine.wasm
    ↓ Tauri embed (compile only — no FPR/rebake)
dist/desktop-tauri/
```

V1 sidecars (FPR, runtime_identity.json, install_manifest.json) are **no longer written** by the active build chain.

---

## 7. Certification flow — RETIRED (V1 only)

See `_archive/installer_pipeline_v1/release/` for archived modules.

---

## 8. Production runtime flow (Windows desktop)

```
OraeAevara.exe (launcher)
    → tauri/OraeAevara.exe (ORAE_PACKAGE_ROOT)
        → WebView loads frontend/dist/
            → BackendProviderRelease.tsx
                → emitBootstrapTrace()
                → resolveInstallRoot()
                → validateInstallation()
                → verifyRuntimeIdentity()
                → wasmLoader → engine.wasm
                    → calendar.ast(t)   ← sole AST computation path
```

**Protected:** install root system, runtime identity, WASM execution, temporal authority, `calendar.ast`.

---

## 9. Duplicate systems — V1 retired

V1 duplicate systems are archived. See `dist/ci/duplicate_systems.json` (CLEAN-13) for historical analysis.

---

## 10. Archive conventions

| Location | Purpose |
|----------|---------|
| `_archive/legacy_runtime/` | Moved staging/install trees (CLEAN-11/12/13) |
| `_archive/experimental_builds/` | Legacy platform builders, CI gates, obsolete scripts |
| `_archive/ci_reports/` | Historical `dist/ci/` snapshots |
| `_archive/installer_pipeline_v1/release/clean_17_legacy/` | Non-active `buildlib/` modules (V1 tooling) |
| `legacy/` | Frozen repo history (pre-constitution) |
| `CALENDAR/_archive/` | Deprecated calendar code (protected) |
| `docs/archive/` | Deprecated phase documentation |

**Rule:** Never mix archived material with active production paths.

---

## 11. Forensic reports

| Report | Path |
|--------|------|
| CLEAN-17 summary | `dist/ci/current/clean_17_report.json` |
| Build graph | `docs/development/BUILD_GRAPH.md` |
| Vocabulary audit | `dist/ci/current/vocabulary_audit.json` |
| Repository inventory | `dist/ci/current/repository_inventory.json` |
| Dependency graph | `dist/ci/current/dependency_graph.json` |

---

## 12. Readiness for Installer Pipeline V2

After CLEAN-18 (repository structurally frozen):

- **`dist/artifacts/`** is the sole authoritative build output tree
- **`dist/packages/`** reserved for Installer Pipeline V2 distributables
- Root governance docs only; operational docs under `docs/`
- **V2 not implemented** — see [BUILD_GRAPH.md](../development/BUILD_GRAPH.md)

---

## 13. Phase CLEAN-15 — Artifact forensics (files, not code)

**Investigation only** — no deletions performed. Regenerate:

```bash
python scripts/run_phase_clean_15.py
```

### Key verdicts

| Question | Answer |
|----------|--------|
| What is `release/`? | **SOURCE / TOOLING** (Python library), not generated. 9 V1 stubs + ~10 legacy CI modules + ~5 active helpers |
| What is `dist/`? | **GENERATED** mix — only `dist/wasm`, `dist/desktop-tauri`, `dist/ci` are canonical; staging/windows are V1 orphans |
| Stale V1 on disk? | `frontend/dist/.orae-frontend-provenance.json`, `install_manifest.json`, `runtime_identity.json` — **DELETE** (no active writer) |
| `wasm_sync.py`? | Active minimal helper but uses V1 **"certified"** vocabulary — rename for V2 |
| `build_release_all.py`? | Now build-only orchestrator (not installer) — consider rename to `build_project.py` |

### Example: `frontend/dist/install_manifest.json`

| Field | Value |
|-------|-------|
| Created by | V1 `release/install_manifest.py` (archived) |
| Still read by | `AstroApp/src/runtime/installRoot.ts`, `validateInstallation.ts` |
| Still written by | **Nothing** (active build chain) |
| Regenerable? | No (until V2 defines new writer) |
| Disposition | **DELETE** stale file; runtime TS unchanged |

### Reports (`dist/ci/`)

| Report | File |
|--------|------|
| Writable directories | `writable_directory_report.json` |
| Artifact ownership (3,000 files) | `artifact_ownership_report.json` |
| Vocabulary audit | `vocabulary_audit.json` |
| `release/` audit | `release_folder_audit.json` |
| `dist/` audit | `dist_audit.json` |
| Dependency graph | `artifact_dependency_graph.json` |
| Redundancy analysis | `redundancy_report.json` |

### Disposition summary (3,000 artifacts scanned)

| Disposition | Count | Meaning |
|-------------|-------|---------|
| REGENERATE | 2,795 | Cargo caches + canonical build outputs |
| ARCHIVE | 74 | V1 installer trees, legacy platform dist |
| DELETE | 14 | V1 sidecars, stale caches |
| KEEP | 18 | contract/, ci reports |
| UNKNOWN | 99 | Needs manual review |

**Estimated removable:** 30–45% of `release/` tooling + historical `dist/` trees before V2.

---

## 14. Phase CLEAN-16 — Artifact cleanup (implemented)

```bash
python scripts/run_phase_clean_16.py
```

| Action | Result |
|--------|--------|
| V1 sidecars removed | 14 files (FPR, install_manifest, runtime_identity + mirrors) |
| `release/` collapsed | **7 modules** remain active |
| Legacy `release/` | 24 modules → `_archive/installer_pipeline_v1/release/clean_16_legacy/` |
| Dead `dist/` trees | `OraeAevara_staging`, `windows`, `release/v1.0.1` → `_archive/legacy_runtime/20260703T031205Z/` |
| Renamed | `wasm_sync.py` → `wasm_copy.py`; orchestrator → `build_project.py` |

**Remaining `release/`:** `wasm_copy.py`, `hash_utils.py`, `constants.py`, `artifact_scan.py`, `frontend_export_lock.py`, `v1_retired.py`, `__init__.py`

Report: `dist/ci/clean_16_report.json`

**Deferred (UNKNOWN):** None blocking V2 design. `tests/` import `release.*` shims intentionally.

---

## 15. Phase CLEAN-17 — Infrastructure simplification (implemented)

```bash
python scripts/audit/run_phase_clean_17.py
# or: python scripts/run_phase_clean_17.py  (root wrapper)
```

| Action | Result |
|--------|--------|
| `release/` renamed | **`buildlib/`** — shared Python build utilities |
| `release/` retained | Compatibility shims only (active + archived module loaders) |
| `scripts/` reorganized | `build/` (7), `audit/` (11), `dev/` (12); 92 scripts archived |
| `dist/ci/` simplified | Historical JSON → `_archive/ci_reports/`; current → `dist/ci/current/` |
| `docs/` reorganized | `architecture/`, `development/`, `calendar/`, `cosmology/`, `archive/` |
| Build graph | `docs/development/BUILD_GRAPH.md` |

**Active `buildlib/`:** `wasm_copy.py`, `hash_utils.py`, `constants.py`, `artifact_scan.py`, `frontend_export_lock.py`, `v1_retired.py`, `__init__.py`

Report: `dist/ci/current/clean_17_report.json`

---

## 16. Phase CLEAN-18 — Repository finalization (implemented)

```bash
python scripts/audit/run_phase_clean_18.py
```

| Action | Result |
|--------|--------|
| Root cleanup | `README_FIRST_RUN.md` → `docs/development/`; scratch files archived |
| `dist/` layout | `artifacts/{wasm,frontend,desktop}`, `packages/`, `ci/{current,archive}`, `archive/` |
| Canonical outputs | Build chain writes only under `dist/artifacts/` |
| Compat junctions | `frontend/dist`, `dist/wasm`, `dist/desktop-tauri` → artifacts |
| `REPOSITORY_MAP.md` | Quick two-minute repository orientation at repo root |

Report: `dist/ci/current/clean_18_report.json`
