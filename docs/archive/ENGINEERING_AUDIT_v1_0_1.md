# Orae Aevara — Engineering Audit v1.0.1

**Phase:** 26E.1 (read-only)  
**Date:** 2026-06-28  
**Product release:** 1.0.1  
**Engine contract:** v1  
**WASM engine:** 1.0.0  
**Calendar artifact:** calendar_v1-1-1  

**Scope:** Entire repository — `engine/`, `AstroApp/`, `tauri/`, `release/`, `scripts/`, `tests/`, `packaging/`, `wasm/`, `docs/`, root launchers, `legacy/`, `dist/` (build outputs on disk).

**Method:** Static analysis, cross-reference grep, script inventory (70 Python scripts), test inventory (103 test modules), documentation inventory (48 `docs/*.md` files), packaging tree review. No code modified.

**Context:** Runtime architecture is **frozen** (Universal WASM production, Engine Contract v1, sealed installers, release certification). This audit evaluates **engineering hygiene and maintainability**, not architectural correctness.

---

## Executive Summary

Orae Aevara v1.0.1 has a **coherent, frozen production architecture** with a clear canonical release pipeline (`build_release_all.py` → certification gate). Primary user-facing documentation was synchronized in Phase 26D.3. The **production runtime path is clean**.

However, the repository carries **substantial pre–Phase 26 legacy surface area**: deprecated build wrappers, FastAPI-era verification scripts, embedded-Python launcher branches, stale phase documentation, overlapping test clusters, and dead mobile native-engine scaffolding. None of this blocks a certified release if the gate passes, but it increases maintainer confusion and CI noise.

| Dimension | Assessment |
|-----------|------------|
| Production architecture | **Frozen and consistent** |
| Canonical build path | **Single orchestrator exists** |
| Legacy / dead code | **Moderate debt** (~15–25 removable files P0/P1) |
| Documentation | **Primary docs current; ~30 phase docs stale** |
| Test suite | **Broad (103 files); overlap in 26x/offline clusters** |
| Naming consistency | **Good product docs; mixed internal identifiers** |
| Release readiness | **Publishable with certification; not yet engineering-minimal** |

### Repository Health Score: **74 / 100**

| Category | Weight | Score | Notes |
|----------|--------|-------|-------|
| Runtime purity | 25% | 92 | WASM-only production enforced in code + gate |
| Build system clarity | 20% | 78 | Canonical path clear; deprecated wrappers remain |
| Test relevance | 15% | 68 | Overlap; `test_release_bundle.py` stale |
| Documentation accuracy | 15% | 80 | README/checklist current; many phase docs obsolete |
| Dead code / legacy files | 15% | 55 | Embedded Python chain, orae-engine stub, verifiers |
| Naming & hygiene | 10% | 70 | `oracle-llm` Poetry name; mixed folder names |

### Release Recommendation

**Proceed with v1.0.1 publication** when:

1. `python scripts/build_release_all.py` completes on maintainer hosts  
2. `verify_release_offline_seal.py --write-report --strict` passes  
3. `ci_release_gate.py` passes (required stages; optional WASM parity may SKIP)  
4. `release_certification.json` reports `"certified": true`

**Post-release engineering cleanup (26E.2+)** is recommended but **not a blocker** for shipping if certification artifacts validate.

---

## Category A — Dead Code

### A.1 Engine (`engine/` — 14 modules)

All engine modules are imported and referenced. No orphaned modules.

| Module / symbol | Reason | Safe to remove? | Risk |
|-----------------|--------|-----------------|------|
| `ReleaseEngineRuntime` | Reference Python engine for golden/parity only; not production selector path | **No** — used by parity tests, `reproducibility_lock`, `build_wasm_engine` | Breaks WASM parity CI when wasmtime present |
| Legacy contract bridge in `contract_v1.py` (`op`/`params` alias) | Contract v1 compatibility | **No** — tested in `test_runtime_adapter_c2` | Breaks legacy vector `legacy_op_bridge` |
| `entrypoint_guard.strict_sockets` parameter | Never passed anywhere in repo | **Yes** (parameter + `_install_socket_block` branch) | Low — dead branch |
| `wasm_determinism.assert_wasm_determinism()` early return when not `wasm` mode | Called from `runtime_wasm` but skips body in `release` mode | **Review** — may be intentional split with `assert_wasm_engine_purity` | Medium — clarify intent before removal |

### A.2 Scripts — unreferenced or stub-only

| Module | Reason | Safe to remove? | Risk |
|--------|--------|-----------------|------|
| `scripts/test_elp_horizons.py` (32 LOC) | Zero repo references | **Yes** | Low — ad-hoc diagnostic |
| `scripts/fetch_elp82b_coefficients.py` (47 LOC) | Zero repo references | **Yes** | Low — one-time data fetch |
| `scripts/phase12_calendar_migration.py` (752 LOC) | One-shot migration; zero callers | **Archive** | Low if migration complete |
| `scripts/stage_mobile_engine.py` (25 LOC) | Hard-fail deprecated stub | **Yes** | Low — directs to `stage_mobile_wasm.py` |

### A.3 AstroApp — disabled native engine path

| Module | Reason | Safe to remove? | Risk |
|--------|--------|-----------------|------|
| `AstroApp/src/engine/embeddedTransport.ts` (15 LOC) | Stub throwing `createEmbeddedEngine()`; not imported by `core.ts` | **Yes** | Low — update tests that read file content |
| `AstroApp/modules/orae-engine/` (4 files) | Native module always rejects; **zero TS imports** of `orae-engine` | **Yes** (after removing `package.json` dep) | Medium — requires Expo module unlink + lockfile regen |
| `OraeEngineModule.kt` | Hard-disabled Phase 26B stub | **Yes** (with module removal) | Medium — EAS prebuild config |

### A.4 Launcher unreachable branches (production)

| Location | Reason | Safe to remove? | Risk |
|----------|--------|-----------------|------|
| `runtime_layout` modes `embedded`, `linux_bundled` | Sealed installers no longer ship Python venv | **Narrow** — keep until layout code simplified | Medium — tests depend on modes |
| `_launch_tauri_shell` npm path when `release=True` | Release uses `_launch_embedded_tauri_binary` only | **Already isolated** | N/A |
| `start_orae_aevara_release_tauri.bat` → `embedded_python\python.exe` | Pre-26D path; sealed release uses `.bat` → Tauri exe | **Update or remove** | Low |

### A.5 COSMOLOGY deprecated re-export shims

| Module | Reason | Safe to remove? | Risk |
|--------|--------|-----------------|------|
| `COSMOLOGY/validation/snapshots.py` | Re-export shim | **Review** — grep consumers | Low–medium |
| `COSMOLOGY/validation/lunar_diagnostics.py` | Re-export shim | **Review** | Low–medium |

---

## Category B — Legacy Files

| File / path | Era | Classification | Recommendation |
|-------------|-----|----------------|----------------|
| `scripts/build_all_platforms.py` | 26B deprecated wrapper | Legacy wrapper | **Delete** — use `build_release_all.py` |
| `scripts/build_orae_aevara_release.py` | 20.7 → 26B deprecated | Legacy wrapper | **Delete** — delegates to `build_windows_installer` |
| `packaging/build/build_orae_aevara_release.bat` | 20.7 | Legacy wrapper | **Delete** |
| `packaging/runtime_manifest.json` | 20.4–21.3 FastAPI era | Historical manifest | **Archive** to `legacy/` or replace with pointer to `release/manifest_builder.py` |
| `scripts/build_embedded_python.py` | 20.6 embedded CPython | Legacy build | **Archive** — dev-only; not in sealed installer path |
| `packaging/build/build_embedded_python.bat` | 20.6 | Legacy wrapper | **Archive** |
| `scripts/verify_embedded_runtime.py` | 20.6 FastAPI package smoke | Legacy verifier | **Archive** |
| `scripts/verify_linux_runtime.py` | 23 Linux venv smoke | Legacy verifier | **Archive** |
| `scripts/verify_portable_release.py` | 20.7 | Legacy wrapper → embedded verifier | **Archive** |
| `scripts/verify_static_runtime.py` | 20.5 HTTP smoke | Legacy verifier | **Archive** |
| `legacy/archive/packaging/windows/orae_aevara.c` | Pre-C# launcher | Historical | **Keep** in `legacy/` |
| `dist/OraeAevara_staging/` (on disk) | Pre-26D Python staging | Stale artifact | **Delete locally** — not in git |
| `dist/release/v1.0.1/` partial tree (on disk) | Pre-26D.1 layout | Stale artifact | **Rebuild** via `stage_release_tree.py` |
| `start_orae_aevara.sh` → `runtime/venv` branch | Linux bundled Python | Legacy launcher | **Keep** until packaged layout unified |
| `scripts/requirements-embedded.txt` | Was full FastAPI embed | **Keep** — now wasmtime-only for any embed edge case |
| `scripts/requirements-embedded-dev.txt` | FastAPI dev stack for embed experiments | **Keep** — dev only |

---

## Category C — Duplicate Functionality

### C.1 Verification (highest duplication)

| Capability | Canonical | Duplicates / overlap |
|------------|-----------|----------------------|
| Offline seal | `release/offline_seal.py` + `scripts/verify_release_offline_seal.py` | Inline in `ci_release_gate.py` |
| Installer seal | `scripts/tauri_bundle.py` (`verify_installer_seal`) | Duplicated in `ci_release_gate._stage_installer_seal`, `build_windows_installer`, `release/offline_seal._verify_desktop_tree_seal` |
| Reproducibility | `release/reproducibility_verify.py` + `scripts/verify_release_reproducibility.py` | Also invoked **inside** `verify_release_offline_seal.py` — **double-run in full gate** |
| Legacy package smoke | — | `verify_embedded_runtime`, `verify_linux_runtime`, `verify_portable_release`, `verify_static_runtime` |
| Doc terminology | `scripts/verify_documentation_sync.py` | Unique — no duplicate |
| Android offline | `scripts/verify_android_offline_mode.py` | Overlaps thematically with `test_phase25_2` |

**Recommendation:** Consolidate installer seal into one exported function (already in `tauri_bundle`); remove reproducibility call from offline seal CLI when gate runs both; **delete or archive** four legacy runtime verifiers.

### C.2 Manifest generation

| Capability | Canonical | Duplicates |
|------------|-----------|------------|
| Release manifest | `release/manifest_builder.py` → `dist/release_manifest.json` | `packaging/runtime_manifest.json` (different schema, stale launcher URLs) |
| Installer embed | `release/installer_assets.py` | Called from `tauri_bundle`, `build_windows_installer` |
| Signing | `release/artifact_signer.py` | Used by manifest builder, stage tree, certification |

**Recommendation:** Deprecate `packaging/runtime_manifest.json` as authoritative; generate human-readable packaging inventory from `build_manifest()` or archive file.

### C.3 JSON canonicalization

| Location | Role |
|----------|------|
| `engine/json_serializer.py` | Engine contract canonical JSON |
| `release/artifact_signer.canonical_manifest_bytes()` | Manifest signing |
| `release/reproducibility_lock.assert_manifest_json_ordered()` | Build reproducibility |

**Recommendation:** **Keep separate** — different domains; no unsafe merge.

### C.4 Version lookup

| Location | Role |
|----------|------|
| `engine/engine_version.py` | Authoritative constants |
| `release/constants.py` | Reads engine_version + app.json |
| `release/installer_config.py` | Installer metadata |
| `AstroApp/app.json` | Expo product version |

**Recommendation:** **Keep** — already centralized via `read_engine_version_constants()`.

### C.5 Asset staging

| Asset | Canonical | Duplicates |
|-------|-----------|------------|
| WASM | `build_wasm_engine.py` | Copied by `stage_mobile_wasm`, `tauri_bundle`, `installer_assets` |
| Mobile WASM | `stage_mobile_wasm.py` | — |
| Desktop tree | `tauri_bundle.stage_desktop_tauri_tree` | `copy_desktop_tree_into` for installers |
| Release tree | `stage_release_tree.py` | Legacy fallbacks to `dist/OraeAevara_v{ver}` |

**Recommendation:** Remove legacy fallbacks in `stage_release_tree.py` after one certified release cycle.

### C.6 Linux AppImage entry points (triple wrapper)

All invoke `scripts/build_linux_appimage.py`:

- `packaging/build/build_linux_appimage.sh`
- `packaging/linux/appimage/build_appimage.sh`
- Called from `build_linux_release.py`

**Recommendation:** Keep one shell wrapper; delete duplicate.

---

## Category D — Build System

### Canonical paths (verified)

| Operation | **Canonical entry** | Status |
|-----------|---------------------|--------|
| **Release build** | `scripts/build_release_all.py` | ✅ Single orchestrator |
| **Windows installer** | `scripts/build_windows_installer.py` | ✅ Via release_all on Windows |
| **Linux release** | `scripts/build_linux_release.py` | ✅ AppImage + Flatpak |
| **Frontend export** | `scripts/build_static_frontend.py --runtime-mode release` | ✅ |
| **WASM build** | `scripts/build_wasm_engine.py` | ✅ |
| **Mobile staging** | `scripts/stage_mobile_wasm.py` | ✅ |
| **Tauri desktop bundle** | `scripts/build_tauri_release.py` + `scripts/tauri_bundle.py` | ✅ |
| **Release tree** | `scripts/stage_release_tree.py` | ✅ |
| **Release certification** | `scripts/ci_release_gate.py` | ✅ |
| **Offline seal** | `scripts/verify_release_offline_seal.py` | ✅ |
| **Reproducibility** | `scripts/verify_release_reproducibility.py` | ✅ |
| **Doc sync audit** | `scripts/verify_documentation_sync.py` | ✅ |

### Legacy / deprecated (non-canonical)

| Entry | Classification |
|-------|----------------|
| `scripts/build_all_platforms.py` | **Deprecated wrapper** → `build_release_all.py` |
| `scripts/build_orae_aevara_release.py` | **Deprecated wrapper** → `build_windows_installer` |
| `scripts/stage_mobile_engine.py` | **Deprecated stub** (exits with error) |
| `scripts/build_embedded_python.py` | **Legacy** — not in sealed pipeline |
| `packaging/build/build_orae_aevara_release.bat` | **Deprecated wrapper** |
| `packaging/build/build_embedded_python.bat` | **Legacy wrapper** |
| `packaging/build/build_orae_aevara_package.bat` | **Standalone** — not in `build_release_all`; OK for dev |
| `packaging/macos/build_macos.sh` | **Parallel path** — not wired into `build_release_all` |
| `scripts/build_orae_aevara_exe.py` | **Sub-step** — C# launcher wrapper; still used by Windows installer |

### macOS gap

No `scripts/build_macos_*.py` in release orchestrator. macOS builds via `packaging/macos/build_macos.sh` only — **documented as dev/partial**, not certified release platform.

---

## Category E — Tests

**Total:** 103 test modules (~52 CALENDAR, ~25 COSMOLOGY/ELP, ~26 release/runtime/packaging).

### Obsolete / stale tests

| Test | Issue | Recommendation |
|------|-------|----------------|
| `tests/test_release_bundle.py` | Expects `dist/OraeAevara_v1.0.1/OraeAevara_Portable.zip` (Phase 20.7 layout), not `dist/release/v1.0.1/` | **Remove or rewrite** for sealed tree |
| `tests/test_runtime_layout.py` | Tests `embedded`, `embedded_dev` Python layouts | **Narrow** if layout modes retired |
| `tests/test_linux_runtime_layout.py` | Tests `linux_bundled` venv layout | **Narrow** post-26D.1 |
| `tests/test_static_ui.py` | FastAPI static mount — **dev only** | **Keep** — valid dev path |
| `tests/test_tauri_launcher_mode.py` | Asserts `127.0.0.1:8000` in `tauri.conf.json` | **Update** — dev URL in config is OK but test documents old coupling |

### Duplicated assertion clusters

| Cluster | Files | Recommendation |
|---------|-------|----------------|
| Offline / FastAPI blocked | `test_offline_enforcement`, `test_phase25_2`, `test_runtime_mode_wasm_c3` | **Merge** 25.2 superset or gate one via other |
| Packaging script scans | `test_phase26c_p0`, `test_phase26d1` | **Merge** D1 supersedes much of C |
| Manifest integrity | `test_release_integrity_c6`, `test_phase26d2` | **Keep both** — C6 build-time, D2 artifact-tree |
| WASM routing | `test_phase26c`, `test_runtime_adapter_c2`, `test_mobile_wasm_c5` | **Keep** — different layers |
| Installer assets | `test_installer_c7`, `test_phase26d1` | **Keep** — C7 metadata, D1 seal |
| `embeddedTransport.ts` content | `test_offline_enforcement`, `test_phase25_2`, `test_phase26c` | **Remove file reads** when stub deleted |

### CI gate test selection (actual)

`ci_release_gate.py` runs:

- Partial `test_release_integrity_c6` (3 tests, not full file)
- `test_phase26c_p0_universal_wasm.py`
- `test_phase26d1_installer_seal.py`
- `test_phase26d2_offline_seal.py`
- `test_installer_c7.py`
- Optional: `test_wasm_parity_c4`, `test_cross_platform_parity_c6`, `test_reproducibility_lock_passes`

**Not in gate:** `test_release_bundle.py`, full `test_offline_enforcement.py`, `test_orae_aevara_launcher.py` (validate subprocess).

### Tests referencing removed architecture

| Reference | Files | Nature |
|-----------|-------|--------|
| `runtime_manifest.json` | None in tests | ✅ Clean |
| `build_orae_aevara_release` | None in tests | ✅ Clean |
| `embedded_python` layout | `test_runtime_layout.py` | Layout detection only |
| `api/` in packages | `test_phase26c`, `test_phase26d1` | **Negative** assertions ✅ |

---

## Category F — Packaging

### Windows

| Item | Status | Recommendation |
|------|--------|----------------|
| `packaging/windows/OraeAevara.iss` | **Active** — Inno Setup | Keep |
| `packaging/windows/OraeAevaraLauncher.cs` | **Updated 26D.1** — launches `tauri/OraeAevara.exe` | Keep |
| `scripts/build_orae_aevara_exe.py` | Builds C# wrapper | Keep — Start Menu icon entry |
| `packaging/build/build_orae_aevara_release.bat` | Deprecated | Delete |
| Duplicate manifest | `release/release_manifest.json` in package vs `packaging/runtime_manifest.json` | Use release/ only |

### Linux

| Item | Status | Recommendation |
|------|--------|----------------|
| `packaging/linux/appimage/` | AppRun template **superseded** by `build_linux_appimage._write_apprun` | Archive static `AppRun` or sync |
| `packaging/linux/appimage/build_appimage.sh` | Duplicate wrapper | Consolidate |
| `packaging/linux/flatpak/` | Active | Keep |
| `packaging/build/build_linux_*.sh` (3 files) | Wrappers | Keep one each |

### Android / iOS

| Item | Status | Recommendation |
|------|--------|----------------|
| `AstroApp/eas.json` | WASM production profiles | Keep |
| `AstroApp/modules/orae-engine/` | Dead native stub | Remove in cleanup |
| `scripts/build_android_release.py`, `build_ios_release.py` | Canonical | Keep |

### Tauri

| Item | Status | Recommendation |
|------|--------|----------------|
| `tauri/src-tauri/` | WASM-only shell | Keep |
| `scripts/tauri_bundle.py` | Staging + seal | Keep |
| `tauri/node_modules/` (gitignored) | Build host only | N/A |

### Stale / unused resources

| Item | Notes |
|------|-------|
| `packaging/runtime_manifest.json` | Contains `api_url_default: http://127.0.0.1:8000`, embedded Python paths — **stale for production** |
| `packaging/linux/appimage/appimage-builder.yml` | May be unused if `appimagetool` path used directly — verify |
| Root `OraeAevara.bat` in **old staging** (on disk) | Pre-26D; references Python launcher |

---

## Category G — Documentation

**Total:** 48 markdown files in `docs/` (+ root README files).

### Current (authoritative — keep)

| Document | Role |
|----------|------|
| `README.md` | Public homepage |
| `README_FIRST_RUN.md` | Dev + end user |
| `docs/ARCHITECTURE_HISTORY.md` | Deprecation archive |
| `docs/ORAE_AEVARA_BUILD_PIPELINE.md` | Build pipeline |
| `docs/ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md` | Release gate |
| `docs/ORAE_AEVARA_v1_0_1_RELEASE.md` | Release notes |
| `tauri/README_TAURI.md` | Desktop shell |
| `mobile/README.md` | Mobile WASM |
| `engine/ENGINE_CONTRACT_v1.md` | Contract spec |

### Stale / contradictory (archive — do not delete domain science docs)

| Document | Issue | Recommendation |
|----------|-------|----------------|
| `docs/ORAE_AEVARA_PHASE20_*.md` (6 files) | FastAPI-first, embedded Python, `127.0.0.1:8000` | **Archive** — pointer in ARCHITECTURE_HISTORY |
| `docs/ORAE_AEVARA_PHASE23_LINUX_DISTRIBUTION.md` | venv launcher, `runtime_manifest.json` | **Archive** |
| `docs/ORAE_AEVARA_RUNTIME_DEPENDENCIES.md` | References `packaging/runtime_manifest.json` as machine-readable | **Update or archive** |
| `docs/ORAE_AEVARA_REPOSITORY_*.md` (5 files) | Pre-26B inventory/audit | **Archive** |
| `docs/ORAE_AEVARA_LINUX_INSTALL.md` | Loopback URLs, Poetry-first | **Archive or rewrite** |
| `docs/ORAE_AEVARA_PACKAGING_INVENTORY.md` | Embedded runtime inventory | **Archive** |
| `docs/ORAE_AEVARA_CODE_SIGNING.md` | References `build_orae_aevara_release.py` | **Update** signing doc only |

### Domain / science docs (keep — not packaging)

CALENDAR phase docs, COSMOLOGY status, TIME_MODEL, EVENT_GRAPHS, etc. — **keep**; orthogonal to runtime packaging.

### Duplicates

| Pair | Notes |
|------|-------|
| `docs/ORAE_AEVARA_v1_0_1_RELEASE.md` | Single file (path casing duplicate on Windows harmless) |
| Phase 20.5 vs 20.6 vs 20.7 distribution docs | Overlapping narrative — consolidate in ARCHITECTURE_HISTORY |

### Documentation tooling

| Tool | Status |
|------|--------|
| `scripts/verify_documentation_sync.py` | **Active** — scans primary docs |
| Phase docs excluded from scan | Correct — historical |

---

## Category H — Naming Consistency

| Term | Usage | Consistency |
|------|-------|-------------|
| **Orae Aevara** | Product name in UI, docs, installers | ✅ Consistent in user-facing |
| **OraeAevara** | Executables, ZIP names, repo folder | ✅ Consistent |
| **ORAE / Orae** | Doc prefixes `ORAE_AEVARA_*`, env vars `ORAE_*` | ✅ Internal convention |
| **oracle-llm** | `pyproject.toml` Poetry package name | ⚠️ **Historical** — not renamed |
| **AstroApp** | Expo slug/folder | ⚠️ Legacy folder name vs product |
| **Engine Contract v1** | Docs + `engine/ENGINE_CONTRACT_v1.md` | ✅ |
| **Runtime** | `ORAE_PRODUCT_RUNTIME`, `runtime_selector` | ✅ Dev vs release clear |
| **Release / Certification** | `release/`, certification JSON | ✅ Post-26D.2 |
| **Manifest** | Three concepts: Contract vectors, `manifest.json`, `release_manifest.json` | ⚠️ **Ambiguous word** — document disambiguation |
| **WASM engine** vs **engine.wasm** | Used interchangeably | ✅ Acceptable |

**Recommendation:** Add glossary to README (optional P2); rename Poetry package deferred.

---

## Category I — Repository Hygiene Markers

Grep for `TODO`, `FIXME`, `XXX`, `TEMP`, `HACK`, `remove later` in source:

| Marker | Count in `.py/.ts/.rs` | Notes |
|--------|------------------------|-------|
| `TODO` | **0** | Clean |
| `FIXME` | **0** | Clean |
| `XXX` | **0** | Clean |
| `HACK` | **0** in source | Appears in audit JSON metadata only |
| `deprecated` | Multiple | **Intentional** — stubs, docstrings, ARCHITECTURE_HISTORY |
| `legacy` | Many | **Intentional** — CALENDAR archive, COSMOLOGY paths, `legacy/` tree |
| `remove later` | **0** | Clean |

### Classified intentional legacy markers

| Location | Classification |
|----------|----------------|
| `scripts/stage_mobile_engine.py` | P0 delete candidate |
| `scripts/build_all_platforms.py` | P0 delete candidate |
| `AstroApp/modules/orae-engine/` | P1 delete candidate |
| `CALENDAR/_archive/` | Keep — forensic archive |
| `legacy/` (~1072 files) | Keep — explicit archive per Phase 18B |

---

## Category J — Directory Hygiene

| Directory | Purpose | Recommendation |
|-----------|---------|----------------|
| `legacy/` | Phase archives, old audits, UI | **Keep** — do not merge into main tree |
| `CALENDAR/_archive/` | Forensic SWAS / deprecated models | **Keep** |
| `embedded_python/` (gitignored build output) | Pre-26D dev embed | **Stop generating**; delete local |
| `dist/OraeAevara_staging/` (local) | Old Python staging | **Delete local** after sealed rebuild |
| `dist/OraeAevara_v1.0.1/` (local) | Legacy release output path | **Delete local** — use `dist/release/` |
| `dist/desktop-tauri/` | Canonical Tauri staging | **Keep** (build artifact) |
| `dist/release/` | Certified release tree | **Keep** |
| `frontend/dist/` | Static export | **Keep** |
| `AstroApp/node_modules/` | Dev dependency | Gitignored ✅ |
| `tauri/node_modules/` | Build host | Gitignored ✅ |
| `__pycache__/` | Python bytecode | Gitignored ⚠️ some tracked modifications on disk |
| `packaging/linux/appimage/AppRun` | Static template | **Archive** if generator is authoritative |

---

## Category K — Dependency Audit

### Python (`pyproject.toml`)

| Dependency group | Packages | Required for |
|------------------|----------|--------------|
| Core | (empty — COSMOLOGY/CALENDAR pure Python) | Engine domain |
| `[project.optional-dependencies] api` | fastapi, uvicorn | **Dev only** |
| `[dependency-groups] api` | fastapi, uvicorn | **Dev only** |
| `[dependency-groups] wasm` | wasmtime | **CI parity / dev** — optional at gate |
| `dev` | pytest | Tests |

### Embedded requirements files

| File | Contents | Role |
|------|----------|------|
| `scripts/requirements-embedded.txt` | wasmtime, typing-extensions | Legacy embed path — minimal |
| `scripts/requirements-embedded-dev.txt` | FastAPI stack | Dev embed experiments |

### Node (`AstroApp/package.json`)

| Dependency | Role | Production? |
|------------|------|-------------|
| expo*, react-native* | Mobile/desktop UI | Bundled in export |
| `orae-engine` | Native Python bridge | **Dead** — remove |
| `@tauri-apps/api` | Tauri IPC from web | Desktop shell |

### Rust (`tauri/Cargo.toml`)

| Crate | Role |
|-------|------|
| tauri, wry | Native shell | Build host → embedded binary |

### Toolchain summary

| Tool | End user | Build host | Dev |
|------|----------|------------|-----|
| Python/Poetry | No | Yes | Yes |
| Node/npm | No | Yes | Yes |
| Rust/cargo | No | Yes | Optional |
| wasmtime | No | Optional (CI) | Parity |
| Inno Setup | No | Windows build | — |
| appimagetool | No | Linux build | — |
| EAS CLI | No | Mobile cloud build | — |

---

## Category L — Release Readiness

### Engineering clean?

**Partially.** Production code path is clean; repository surface includes legacy wrappers and verifiers from Phases 20–23.

### Maintainable?

**Yes, with caveats.** Canonical pipeline and certification gate provide a single truth. New contributors may be misled by phase docs and `packaging/runtime_manifest.json`.

### Publishable?

**Yes** — if certification gate passes on built artifacts. Engineering debt does not invalidate WASM runtime or sealed installer design.

### Long-term stable?

**Yes** — Engine Contract v1 frozen, `RELEASE_FROZEN = True`, golden WASM replay, reproducibility lock. Cleanup is hygiene, not architectural instability.

---

## Recommended Cleanup List

### P0 — Safe before or immediately after v1.0.1 tag (low risk)

| Item | Type | Est. LOC |
|------|------|----------|
| Delete `scripts/stage_mobile_engine.py` | Script | 25 |
| Delete `scripts/build_all_platforms.py` | Script | 55 |
| Delete `scripts/build_orae_aevara_release.py` + `.bat` | Script + wrapper | 45 |
| Delete `scripts/test_elp_horizons.py` | Script | 32 |
| Delete `scripts/fetch_elp82b_coefficients.py` | Script | 47 |
| Remove `AstroApp/src/engine/embeddedTransport.ts` + update tests | TS stub | 15 |
| Remove `orae-engine` from `AstroApp/package.json` + module folder | Dead native dep | ~40 |
| Fix/remove `start_orae_aevara_release_tauri.bat` embedded_python branch | Launcher | 10 |
| Rewrite or delete `tests/test_release_bundle.py` | Stale test | 17 |
| Remove reproducibility double-call in gate/offline seal | Dedup | ~10 |

**P0 subtotal:** ~15 files, **~300 LOC** (+ lockfile churn for npm)

### P1 — Post-release hygiene (medium risk — requires test/CI updates)

| Item | Type | Est. LOC |
|------|------|----------|
| Archive `scripts/build_embedded_python.py` + bat | Legacy build | 140 |
| Archive 4 legacy verifiers (`verify_embedded/runtime/linux/portable/static`) | Scripts | ~300 |
| Archive `packaging/runtime_manifest.json` → pointer doc | Manifest | 286 JSON |
| Merge `test_phase26c` + `test_phase26d1` packaging scans | Tests | ~80 |
| Merge offline test cluster (25.2 + enforcement) | Tests | ~130 |
| Narrow `runtime_layout.py` embedded modes + layout tests | Runtime | ~150 |
| Consolidate Linux AppImage shell wrappers (3→1) | Packaging | ~30 |
| Update/archive 9 `ORAE_AEVARA_PHASE20_*` + repository audit docs | Docs | N/A |
| Remove `stage_release_tree.py` legacy dist fallbacks | Script | ~15 |

**P1 subtotal:** ~20 files touched, **~1,000+ LOC** scripts/tests + doc archive

### P2 — Optional / long-term

| Item | Type | Est. LOC |
|------|------|----------|
| Archive `scripts/phase12_calendar_migration.py` | One-shot | 752 |
| Move 20+ `generate_phase*_audit.py` to `tools/audits/` | Organization | ~3,000+ |
| Rename Poetry package `oracle-llm` → `orae-aevara` | Metadata | Trivial |
| Rename `AstroApp/` folder | Breaking | Large |
| Prune `legacy/` duplicate artifacts if disk size matters | Archive | 1000+ files |
| Wire macOS into `build_release_all` or document exclusion | Build | TBD |
| Remove `entrypoint_guard.strict_sockets` dead branch | Engine | ~20 |
| Add glossary for Manifest terms | Docs | — |

**P2 subtotal:** **~4,000+ LOC** optional; mostly ops/audit generators

---

## Estimated Totals

| Priority | Files removable/archivable | LOC removable (approx.) |
|----------|--------------------------|-------------------------|
| **P0** | 12–15 | 300–400 (+ npm lockfile) |
| **P1** | 18–25 | 1,000–1,500 |
| **P2** | 25+ | 4,000+ (mostly audit generators) |
| **Combined P0+P1** | ~35 | **~1,500–2,000 LOC** meaningful cleanup |

*Does not include `legacy/` tree (intentional archive, ~1072 files) or `node_modules/`.*

---

## Engineering Debt Remaining (post-audit)

1. **Dual manifest systems** — `packaging/runtime_manifest.json` vs `release/manifest_builder.py`
2. **Legacy verification suite** — four FastAPI-era smoke scripts still in tree
3. **Test overlap** — Phase 25/26/offline clusters assert similar invariants
4. **Dead mobile native module** — `orae-engine` Expo module stub
5. **Stale local build artifacts** — pre-26D staging trees on maintainer disks
6. **Phase documentation sprawl** — 9+ Phase 20/21 docs contradict current README
7. **macOS not in release orchestrator** — manual shell script only
8. **Poetry package name drift** — `oracle-llm` vs Orae Aevara product name
9. **Reproducibility invoked twice** in full certification flow
10. **`test_release_bundle.py`** — not aligned with `dist/release/v1.0.1/` layout

---

## Final Release Recommendation

| Question | Answer |
|----------|--------|
| Is the **runtime** ready for v1.0.1? | **Yes** — frozen Contract v1, WASM production, sealed installers |
| Is the **certification pipeline** ready? | **Yes** — 26D.2 gate with staged PASS/SKIP/FAIL |
| Is the **repository** engineering-minimal? | **No** — P0/P1 cleanup recommended post-tag |
| Block release on cleanup? | **No** — cleanup is maintainability, not correctness |
| Block release if certification fails? | **Yes** — offline seal and manifest integrity are mandatory |

**Verdict:** **APPROVE v1.0.1 release** upon successful `build_release_all` + certification artifacts. Schedule **Phase 26E.2 — Legacy Surface Removal** for P0/P1 items above.

---

## Appendix — Script inventory summary

| Category | Count |
|----------|-------|
| Total `scripts/*.py` | 70 |
| Canonical release chain | 12 |
| Deprecated/stub | 3 |
| Legacy verifiers | 4 |
| Legacy embedded Python | 1 |
| Platform builders | 8 |
| Certification | 4 |
| Audit/data generators | 20+ |
| Calendar/cosmology ops | 15+ |
| Ad-hoc/unreferenced | 3 |

## Appendix — Test inventory summary

| Category | Count |
|----------|-------|
| Total test modules | 103 |
| In CI release gate | ~8 files / subsets |
| Stale (pre-26D layout) | 1 (`test_release_bundle`) |
| Overlapping offline/26 | 6 files |

---

*End of Engineering Audit v1.0.1 — read-only, no repository modifications.*
