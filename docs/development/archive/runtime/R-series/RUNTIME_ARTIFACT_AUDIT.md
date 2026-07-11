<!-- HISTORICAL_ARCHIVE_NOTICE -->
> # Historical Archive Notice
>
> This document describes a prior Runtime development state.
>
> It is preserved for provenance and engineering history.
>
> It is **NOT** authoritative for Runtime 1.0.
>
> Current Runtime authority: [`docs/runtime/README.md`](../../../../runtime/README.md)

---
# OBS-3A â€” Runtime Artifact Audit

**Phase:** OBS-3A (Investigation only Â· Documentation only Â· No code changes)  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Prerequisites:** OBS-1A âœ“ Â· OBS-1B âœ“ Â· OBS-2 âœ“  
**Date:** 2026-06-26

---

## Executive Summary

This audit traces how Orae Aevara **builds, stages, mirrors, verifies, and consumes** runtime artifacts today â€” from source generation through shell execution.

### What is a "Runtime Bundle" today?

Orae does **not** yet ship a single named **Executable Runtime Bundle** containing all engines, substrates, and scientific packages. The closest existing construct is the **UAEC unified bundle** (`dist/artifacts/unified/`), defined by `buildlib/uaec.py` schema `orae-uaec/v1` version `3.0-crystallized`.

UAEC currently assembles **five required artifacts**:

| UAEC member | Role |
|-------------|------|
| `engine.wasm` | Calendar WASM engine |
| `wasmManifest.json` | WASM provenance / identity manifest |
| `aevara_state.json` | Temporal + contract witness |
| `artifact_pack.json` | Calendar data pack (provenance copy; also embedded in WASM) |
| `cosmology_bundle.zip` | Curated COSMOLOGY Python tree for Pyodide |

Plus `uaec_manifest.json` (SHA256 index of the five files).

**What UAEC does not include:** Pyodide runtime (`pyodide.js`, `pyodide.wasm`, Python stdlib, package wheels). Those are loaded at runtime from **jsDelivr CDN** by default (`wasm/pyodide_bridge/types.ts`).

### Headline findings

1. **Calendar runtime is largely offline-capable** when WASM and manifests are staged in `AstroApp/assets/` or mirrored into a static export.

2. **Cosmology runtime is not offline-capable** in certified release paths today. It depends on:
   - **Network:** jsDelivr Pyodide CDN (`PYODIDE_INDEX_URL`)
   - **Local fetch:** `cosmology_bundle.zip` at `/artifacts/pyodide/cosmology_bundle.zip` â€” present only after a **successful** full static frontend build + UAEC mirror; **not** in `AstroApp/assets/` for mobile.

3. **Distribution is fragmented by shell.** `mirror_unified_to_expo()` copies WASM + three JSON manifests to Expo assets but **excludes** `cosmology_bundle.zip`. `mirror_unified_to_frontend_assets()` is the only mirror that places cosmology zip into the export tree.

4. **Provenance is mature for WASM and cosmology bundle** (freeze lock, aevara state, cosmology bundle provenance, FPR, TER, release.lock). **Pyodide runtime is unmanaged** â€” no build witness, no staged hash, no UAEC membership.

5. **Substrate currently discovers assets** via hardcoded defaults and environment variables â€” not via a resolved Runtime Bundle handle from a distribution layer (OBS-3B target refinement).

### Guiding principle

| Phase | Role |
|-------|------|
| OBS-1A | Audited execution bootstrap |
| **OBS-3A** | **Audits distribution** |
| OBS-3B (next) | Specifies what a complete runtime bundle **should** be |

---

## 1. Runtime Artifact Inventory

For each artifact: filename, purpose, producer, canonical location, mirrored locations, runtime consumer, load mechanism, provenance source.

### 1.1 Calendar engine artifacts

| Artifact | Purpose | Producer | Canonical location | Mirrored locations | Consumer | Load mechanism | Provenance |
|----------|---------|----------|-------------------|-------------------|----------|----------------|------------|
| **engine.wasm** | Calendar WASM engine binary | `scripts/build/build_wasm_engine.py` (cargo + wasm-opt) | `dist/artifacts/wasm/engine.wasm` | `AstroApp/assets/wasm/engine.wasm` (stage_mobile_wasm); `dist/artifacts/unified/engine.wasm`; `dist/artifacts/frontend/assets/wasm/` (post-export sync); desktop mirrors | `calendarBackend` â†’ `resolveEngineArtifacts()` â†’ `instantiateWasmEngine()` | Web: `fetch('/assets/wasm/engine.wasm')`; Native: `expo-asset` + `require()` | `contract.freeze.lock.json` WASM SHA; `wasmManifest.json`; `aevara_state.json` |
| **wasmManifest.json** | WASM identity, SHA, golden lookup keys | `scripts/build/stage_mobile_wasm.py` (from staged WASM + `engine/engine_version.py`) | Written to `AstroApp/assets/wasmManifest.json` | `dist/artifacts/unified/`; frontend/desktop asset trees | `resolveEngineArtifacts.ts`, `runtimeIdentity.ts` | Bundled import or `fetch('/assets/wasmManifest.json')` | Cross-checked vs `aevara_state.wasm_sha256` in release mode |
| **aevara_state.json** | Temporal fingerprint + contract witness | `buildlib/aevara_state.write_aevara_state_lock()` (from `build_wasm_engine.py`) | `contract/temporal/aevara_state.lock.json` + `AstroApp/assets/aevara_state.json` | `dist/artifacts/unified/`; frontend/desktop | `resolveEngineArtifacts.ts`, `getAevaraState.ts` | Bundled import or fetch | `ORAE-AEVARA-STATE-SIGNATURE-V1:` witness |
| **artifact_pack.json** | Frozen calendar artifact data | `scripts/build/pack_wasm_calendar_artifact.py` | `wasm/calendar/artifact_pack.json` | `AstroApp/assets/` (UAEC copy); `dist/artifacts/unified/` | **WASM compile-time only** (`include_str!` in `wasm/src/calendar_artifact.rs`) | Embedded in `engine.wasm` â€” TS copy is provenance-only | Freeze lock + pack versioning |
| **contract.freeze.lock.json** | Contract + WASM + golden coverage lock | `buildlib/contract_freeze.write_freeze_lock()` | `contract/freeze/contract.freeze.lock.json` | N/A (build witness) | `wasm_copy.py` verification at copy time | Build-time assert | `orae-contract-freeze/v1` |
| **canonical_outputs.json** | Golden oracle vectors | `build_wasm_engine.py` golden generation | `wasm/golden/canonical_outputs.json` | Referenced by `wasmManifest.golden_lookup_keys` | WASM tests / certification | Build-time | Freeze lock coverage |

### 1.2 Cosmology / Pyodide artifacts

| Artifact | Purpose | Producer | Canonical location | Mirrored locations | Consumer | Load mechanism | Provenance |
|----------|---------|----------|-------------------|-------------------|----------|----------------|------------|
| **cosmology_bundle.zip** | Curated COSMOLOGY Python modules for Pyodide VFS | `buildlib/pyodide_bundle.build_cosmology_bundle()` | `dist/artifacts/pyodide/cosmology_bundle.zip` | `dist/artifacts/unified/`; `dist/artifacts/frontend/artifacts/pyodide/` (post-export only) | `pyodideSubstrate` â†’ `mountCosmologySource()` | `fetch(zipUrl)` + fflate unzip â†’ Pyodide FS | `.orae-cosmology-bundle-provenance.json`; `pyodide_manifest.json` inside zip |
| **pyodide_manifest.json** (inside zip) | Module inventory inside bundle | `build_cosmology_bundle()` | Inside `cosmology_bundle.zip` | Same as bundle | Build/validation only at runtime | N/A at TS runtime | `orae-pyodide-cosmology/v1` |
| **pyodide.js** | Pyodide loader script | **Not built by Orae** â€” npm `pyodide@0.27.7` for Node; CDN for browser | No canonical repo path | None staged | `platform/loadPyodide.web.ts` | `<script src="{indexURL}pyodide.js">` | **Unmanaged** |
| **pyodide.wasm** + **python_stdlib** + wheels | Pyodide interpreter + stdlib | **Not built by Orae** â€” fetched from index URL | CDN: `https://cdn.jsdelivr.net/pyodide/v0.27.7/full/` | None staged | `window.loadPyodide({ indexURL })` | Network fetch by Pyodide loader | **Unmanaged** |

### 1.3 Distribution / witness artifacts

| Artifact | Purpose | Producer | Canonical location | Consumer | Provenance |
|----------|---------|----------|-------------------|----------|------------|
| **uaec_manifest.json** | SHA256 index of UAEC members | `assemble_unified_bundle()` | `dist/artifacts/unified/uaec_manifest.json` | Build validation (`validate_uaec_export`); Metro dev host (optional) | `orae-uaec/v1` |
| **release.lock.json** | Full release parity chain | `buildlib/release_lock.assemble_release_lock()` | `dist/artifacts/desktop/release.lock.json` + copy to `dist/artifacts/frontend/assets/` | `resolveEngineArtifacts.ts` (web `release` mode only) | `ORAE-RELEASE-LOCK-SIGNATURE-V1:` |
| **.orae-frontend-provenance.json** (FPR) | Frontend export tree witness | `buildlib/release_provenance.write_fpr()` | `dist/artifacts/frontend/` | `release_lock`, TER parity | `orae-frontend-provenance/v1` |
| **.orae-tauri-embed-stamp.json** (TER) | Desktop embed witness | `buildlib/release_provenance.write_ter()` | Tauri cargo release dir | `release_lock`, embed parity | `orae-tauri-embed-stamp/v1` |
| **runtime_manifest.json** | Distribution metadata (platform routing) | Manual / distribution tooling | `AstroApp/assets/distribution/runtime_manifest.json` | Distribution docs / tooling | `wasm_bundle_hash` field (not wired to runtime load) |
| **artifact_snapshot.json** | Post-build fingerprint snapshot | `scripts/audit/artifact_integrity_snapshot.py` | `dist/ci/current/` | `validate_artifacts.py` | `orae-artifact-snapshot/v1` |
| **uaec_validation_report.json** | UAEC mirror parity report | `validate_uaec_export()` | `dist/ci/current/` | CI / build gate | `orae-uaec-validation/v1` |

### 1.4 Runtime infrastructure (non-artifact)

| Item | Purpose | Location | Notes |
|------|---------|----------|-------|
| `engine/engine_version.py` | WASM version constants | Source | Updated by `build_wasm_engine.py` |
| `wasm/calendar/artifact_pack.json` | Source calendar data | Source | Packed before cargo build |
| `COSMOLOGY/**/*.py` | Scientific source | Source tree | Filtered into `cosmology_bundle.zip` |

### 1.5 Workspace snapshot (audit date)

**Present in `AstroApp/assets/`:**

- `wasm/engine.wasm` âœ“
- `wasmManifest.json` âœ“
- `aevara_state.json` âœ“
- `artifact_pack.json` âœ“
- `distribution/runtime_manifest.json` âœ“

**Absent from `AstroApp/assets/`:**

- `cosmology_bundle.zip` âœ—
- `uaec_manifest.json` âœ—
- `release.lock.json` âœ—
- Pyodide runtime files âœ—

**`dist/artifacts/` tree:** Not populated in workspace at audit time (requires full `build_project.py`).

**SHA drift observed:** `wasmManifest.wasm_engine_sha256` = `d13b10ddâ€¦` vs `aevara_state.wasm_sha256` = `3f54dd16â€¦` â€” indicates staged WASM and aevara state lock are out of sync (warn in dev; hard-fail under release-lock policy).

---

## 2. Production Pipeline

### 2.1 Build orchestrator

**Primary chain:** `scripts/build/build_project.py` (CLEAN-16)

```
build_project.py
â”œâ”€â”€ build_wasm_engine.py          (unless --skip-wasm)
â”œâ”€â”€ stage_mobile_wasm.py          (unless --skip-mobile)
â”œâ”€â”€ build_cosmology_bundle()      (always)
â”œâ”€â”€ assemble_unified_bundle()
â”œâ”€â”€ mirror_unified_to_expo()
â”œâ”€â”€ build_static_frontend.py      (unless --skip-frontend)
â”‚   â””â”€â”€ mirror_unified_to_frontend_assets()  [also inside build_static_frontend]
â”œâ”€â”€ build_tauri_release.py        (unless --skip-tauri)
â”œâ”€â”€ mirror_unified_to_desktop()
â”œâ”€â”€ assemble_release_lock()       (when Tauri built)
â””â”€â”€ validate_uaec_export() + artifact snapshot + validation
    (unless ORAE_SKIP_ARTIFACT_VERIFY=1)
```

### 2.2 WASM production dependency graph

```mermaid
flowchart TD
  subgraph inputs [Inputs]
    RUST[wasm/ Rust crate]
    PACK_SRC[wasm/calendar source data]
    GOLDEN[golden vectors]
  end

  subgraph wasm_build [build_wasm_engine.py]
    PACK[pack_wasm_calendar_artifact.py]
    GOLDEN_GEN[generate_golden_outputs]
    CARGO[cargo wasm32 build]
    OPT[wasm-opt]
    AEAVARA[write_aevara_state_lock]
    FREEZE[write_freeze_lock]
  end

  subgraph outputs [Outputs]
    WASM[dist/artifacts/wasm/engine.wasm]
    AP[wasm/calendar/artifact_pack.json]
    AE[aevara_state.json + lock]
    FL[contract.freeze.lock.json]
    ENG[engine/engine_version.py]
  end

  PACK_SRC --> PACK --> AP
  AP --> CARGO
  RUST --> CARGO --> OPT --> WASM
  GOLDEN --> GOLDEN_GEN
  WASM --> AEAVARA --> AE
  WASM --> FREEZE --> FL
  WASM --> ENG
```

**Key behavior:** `artifact_pack.json` is compiled into WASM at Rust build time (`include_str!`). The TS-visible copy is for provenance and UAEC membership only.

### 2.3 Cosmology bundle production

```mermaid
flowchart TD
  COSMO[COSMOLOGY/**/*.py source tree]
  BUILD[build_cosmology_bundle]
  ZIP[dist/artifacts/pyodide/cosmology_bundle.zip]
  PROV[.orae-cosmology-bundle-provenance.json]
  MANIFEST[pyodide_manifest.json inside zip]

  COSMO --> BUILD --> ZIP
  BUILD --> PROV
  BUILD --> MANIFEST
```

**Filter rules:** Same prefix allowlist and directory exclusions as runtime mount (`buildlib/pyodide_bundle.py` â†” `wasm/pyodide_bridge/mount/shared.ts`).

### 2.4 UAEC assembly

```mermaid
flowchart TD
  WASM[dist/artifacts/wasm/engine.wasm]
  WM[AstroApp/assets/wasmManifest.json]
  AE[AstroApp/assets/aevara_state.json]
  AP[wasm/calendar/artifact_pack.json]
  CB[dist/artifacts/pyodide/cosmology_bundle.zip]

  ASM[assemble_unified_bundle]
  UNI[dist/artifacts/unified/*]
  UM[uaec_manifest.json]

  WASM --> ASM
  WM --> ASM
  AE --> ASM
  AP --> ASM
  CB --> ASM
  ASM --> UNI
  ASM --> UM
```

**Hard-fail:** Any missing UAEC source file aborts assembly (`uaec.py:92-93`).

### 2.5 Static frontend production order

`build_static_frontend.py` (release mode):

1. `npx expo export -p web` â†’ `dist/artifacts/frontend/`
2. Verify `index.html`, `observatory.html`, `calendar.html`
3. `_stage_wasm_in_export()` â€” freeze-lock-verified WASM sync + wasmManifest copy
4. `scan_ui_bundle_strict()` â€” forbidden string/path purity gate
5. Build cosmology bundle if missing
6. Assemble UAEC unified if missing
7. `mirror_unified_to_frontend_assets()` â€” includes cosmology zip at `artifacts/pyodide/`
8. `write_fpr()` â€” frontend provenance witness

**Critical ordering:** Cosmology mirror runs **after** successful Expo export. Export failure prevents cosmology zip from reaching frontend dist.

### 2.6 Pyodide runtime production

**None.** Pyodide is a devDependency (`AstroApp/package.json`: `pyodide@^0.27.7`) used for Node tests only. No build script stages `pyodide.js`, `pyodide.wasm`, or stdlib into any asset tree.

---

## 3. Distribution Pipeline

### 3.1 Canonical layout

Defined in `buildlib/dist_layout.py`:

| Path | Role |
|------|------|
| `dist/artifacts/wasm/` | Canonical WASM |
| `dist/artifacts/pyodide/` | Canonical cosmology bundle + provenance |
| `dist/artifacts/unified/` | UAEC source of truth |
| `dist/artifacts/frontend/` | Static web export (canonical release web tree) |
| `dist/artifacts/desktop/` | Tauri desktop bundle |
| `dist/ci/current/` | Validation reports |
| `frontend/dist/` | Compatibility junction â†’ `dist/artifacts/frontend` |
| `AstroApp/dist/` | **Ephemeral** local Expo export (dev); not canonical release |

### 3.2 Staging and mirroring matrix

| Step | Function | Source | Destination | When | Conditional | Failure behavior |
|------|----------|--------|-------------|------|-------------|------------------|
| Mobile WASM stage | `stage_mobile_wasm.stage()` | `dist/artifacts/wasm/engine.wasm` | `AstroApp/assets/wasm/engine.wasm` + writes `wasmManifest.json` | `build_project`; EAS prebuild; `npm run stage:wasm` | `--allow-missing` softens | `FileNotFoundError` if WASM missing |
| UAEC assemble | `assemble_unified_bundle()` | 5 source paths | `dist/artifacts/unified/` | `build_project`; `assemble_uaec.py`; inside `build_static_frontend` | Rebuilds if missing | Hard-fail on missing source |
| **Expo mirror** | `mirror_unified_to_expo()` | unified | `AstroApp/assets/wasm/` + 3 JSON files | `build_project` | â€” | Hard-fail if unified missing |
| **Frontend mirror** | `mirror_unified_to_frontend_assets()` | unified | `frontend/assets/*` + `frontend/artifacts/pyodide/cosmology_bundle.zip` | End of `build_static_frontend`; `build_project` | â€” | Hard-fail if unified missing |
| Cosmology export mirror | `mirror_cosmology_bundle_to_export()` | unified cosmology zip | `{frontend}/artifacts/pyodide/` | Called from frontend mirror | â€” | Hard-fail |
| WASM export sync | `wasm_copy.synchronize_wasm_copies_under()` | canonical WASM (freeze-verified) | All `engine*.wasm` under export tree | `build_static_frontend` release | Skipped in `dev` mode | Hard-fail on freeze mismatch |
| Desktop mirror | `mirror_unified_to_desktop()` | unified | `desktop/assets/` + embedded `frontend/dist/assets/` + pyodide | Tauri build | â€” | Hard-fail |
| Release lock copy | `assemble_release_lock()` | desktop lock assembly | `frontend/assets/release.lock.json` | Full `build_project` with Tauri | â€” | Hard-fail on witness chain break |
| Metro dev UAEC host | `metro.uaecHost.js` | `AstroApp/assets/` | HTTP `/assets/wasm/*`, `/assets/*.json` | Metro dev server | â€” | 404 if file missing |
| aevara_state dual-write | `write_aevara_state_lock()` | freeze + vectors | lock file + `AstroApp/assets/aevara_state.json` | WASM build | â€” | Build failure |

### 3.3 Expo mirror gap (evidence)

`mirror_unified_to_expo()` (`buildlib/uaec.py:112-120`):

```python
_copy_unified_file(unified, ENGINE_WASM, EXPO_ASSETS / "wasm" / ENGINE_WASM)
for name in (WASM_MANIFEST, AEAVARA_STATE, ARTIFACT_PACK):
    _copy_unified_file(unified, name, EXPO_ASSETS / name)
```

**Does not copy:** `cosmology_bundle.zip`, `uaec_manifest.json`, Pyodide runtime files.

`expected_mirror_paths()` (`uaec.py:171-201`) documents expo mirror as **four paths** â€” cosmology zip is listed only under `web` and `tauri`, not `expo`.

### 3.4 EAS mobile distribution

`AstroApp/eas.json` preview/production profiles:

- `EXPO_PUBLIC_RUNTIME_MODE=wasm`
- `EXPO_NO_DOTENV=1`
- `prebuildCommand`: `poetry run python scripts/stage_mobile_wasm.py`

**Stages:** WASM + wasmManifest only. No cosmology bundle. No Pyodide runtime.

### 3.5 Release vs development differences

| Aspect | Development | Release / WASM |
|--------|-------------|----------------|
| `EXPO_PUBLIC_RUNTIME_MODE` | `dev` | `release` or `wasm` |
| Execution path | HTTP FastAPI (`devTransport`) | WASM + Pyodide substrates |
| API URLs | Baked in (`EXPO_PUBLIC_COSMIC_API_URL`) | Stripped / forbidden |
| Metro stubs | Full dev modules | `*.release.stub.ts` swaps |
| Frontend build | Optional dev export | Purity scan + FPR + UAEC mirror |
| `release.lock.json` | Not enforced | Enforced on web `release` mode |
| Offline fetch guard | Not installed | `installOfflineFetchGuard()` |

---

## 4. Runtime Consumption

### 4.1 Layered consumption model (current)

```
Shell (Expo / static web / Tauri)
  â†“
Application SDK (facade â†’ RuntimeContractClient)
  â†“
Runtime 1.0 (RuntimeKernel â†’ Dispatcher â†’ Backend)
  â†“
Substrate (WASM engine / Pyodide substrate)
  â†“
Artifacts (resolved by substrate â€” NOT by Runtime)
```

**OBS-3 refinement (not yet implemented):** Substrate should receive a **resolved Runtime Bundle** from a distribution layer rather than discovering assets via defaults. Today substrates resolve paths directly.

### 4.2 Calendar consumption chain

```
facade.ts
  â†’ RuntimeContractClient.executeQuery()
  â†’ RuntimeKernel â†’ dispatcher â†’ calendarBackend
  â†’ resolveEngineArtifacts()
      â€¢ /assets/wasm/engine.wasm
      â€¢ wasmManifest.json (provenance)
      â€¢ aevara_state.json (provenance)
      â€¢ release.lock.json (web release only)
  â†’ instantiateWasmEngine() / executeWasmQuery()
  â†’ WASM (artifact_pack embedded at compile time)
```

**WASM rejects cosmology ops** (`wasm/src/lib.rs`): returns error directing to Pyodide path.

**Environment variables:** `EXPO_PUBLIC_WASM_ENGINE_DEBUG` (logging only). No path override for production.

**Platform resolution:**

| Platform | WASM load |
|----------|-----------|
| Web | `fetch(UAEC_PATHS.wasm)` â†’ `/assets/wasm/engine.wasm` |
| Native (iOS/Android) | `expo-asset` + bundled `require("../../assets/wasm/engine.wasm")` |
| Node tests | `options.wasmPath` override |

### 4.3 Cosmology consumption chain

```
facade.ts (cosmology.live / state.query)
  â†’ RuntimeContractClient
  â†’ RuntimeKernel â†’ dispatcher â†’ cosmologyBackend
  â†’ getCosmologySubstrate()
      1. loadPyodideInstance()     [CDN or node_modules]
      2. mountCosmologySource()    [fetch zip â†’ Pyodide VFS /cosmology_repo]
      3. wireCosmologyBridge()      [CosmologyAPI Python callables]
  â†’ substrate.execute() â†’ pyodide.runPythonAsync()
```

**Environment variables:**

| Variable | Default | Effect |
|----------|---------|--------|
| `EXPO_PUBLIC_PYODIDE_INDEX_URL` | jsDelivr `v0.27.7/full/` | Pyodide loader index |
| `EXPO_PUBLIC_PYODIDE_COSMOLOGY_BUNDLE_URL` | `/artifacts/pyodide/cosmology_bundle.zip` | Cosmology zip fetch URL |
| `PYODIDE_COSMOLOGY_REPO_ROOT` | auto-detect repo root | Node tests: repo walk instead of zip |

**Platform resolution (OBS-2):**

| Platform | Loader resolved | Mount resolved |
|----------|-----------------|----------------|
| Web | `loadPyodide.web.ts` | `mountCosmology.web.ts` |
| Node / default | `loadPyodide.node.ts` | `mountCosmology.node.ts` |
| Native mobile | **Resolves Node implementations** | **Not viable on RN without platform shims** |

### 4.4 Metro dev consumption

`metro.uaecHost.js` serves:

| Route | File |
|-------|------|
| `/assets/wasm/engine.wasm` | `AstroApp/assets/wasm/engine.wasm` |
| `/assets/wasmManifest.json` | `AstroApp/assets/wasmManifest.json` |
| `/assets/aevara_state.json` | `AstroApp/assets/aevara_state.json` |
| `/assets/artifact_pack.json` | `AstroApp/assets/artifact_pack.json` |
| `/assets/uaec_manifest.json` | `AstroApp/assets/uaec_manifest.json` (optional) |

**Not served:** `/artifacts/pyodide/cosmology_bundle.zip`

### 4.5 UAEC vs runtime consumption

| UAEC artifact | Runtime loads at execute? |
|---------------|---------------------------|
| `engine.wasm` | **Yes** (calendar) |
| `wasmManifest.json` | **Yes** (provenance check) |
| `aevara_state.json` | **Yes** (provenance check) |
| `artifact_pack.json` | **No** (embedded in WASM; TS copy unused at runtime) |
| `cosmology_bundle.zip` | **Yes** (cosmology mount) |
| `uaec_manifest.json` | **No** (build/distribution witness only) |

---

## 5. Offline Readiness

### 5.1 Per-artifact network dependency

| Artifact | Offline without network? | Network dependency | Introduced by |
|----------|--------------------------|-------------------|---------------|
| `engine.wasm` | **Yes** (when staged) | None | â€” |
| `wasmManifest.json` | **Yes** | None | â€” |
| `aevara_state.json` | **Yes** | None | â€” |
| `artifact_pack.json` (in WASM) | **Yes** | None | â€” |
| `cosmology_bundle.zip` | **Conditional** | `fetch()` if not bundled locally | Substrate mount; distribution gap for mobile |
| `pyodide.js` | **No** (default) | jsDelivr CDN script load | `loadPyodide.web.ts` + `PYODIDE_INDEX_URL` default |
| Pyodide stdlib/packages | **No** (default) | CDN fetches after loader init | Pyodide runtime internals |
| `release.lock.json` | **Yes** (when present) | None | â€” |

### 5.2 Per-shell offline readiness

| Shell / mode | Calendar ops | Cosmology ops | Notes |
|--------------|--------------|---------------|-------|
| Metro dev (web) | Offline (UAEC host) | **No** â€” CDN + missing zip route | Observatory fails at Pyodide or zip fetch |
| Static web export (after full build) | Offline | **Partial** â€” zip local; Pyodide still CDN | Requires `build_static_frontend.py` success |
| EAS mobile (`wasm` mode) | Offline (bundled WASM) | **No** â€” no zip, no Pyodide in assets, Node loader on RN | Calendar works; cosmology broken |
| Tauri desktop (after full build) | Offline | **Partial** â€” same as web export | Embedded frontend dist |
| Node tests (`test_pyodide_cosmology`) | N/A | Offline via `node_modules/pyodide` + repo walk | Bypasses distribution entirely |

### 5.3 Offline guard interaction

`installOfflineFetchGuard()` (release/wasm modes) blocks remote `fetch()` except same-origin `/assets/`, `/wasm/`, `/static/`, and Tauri local hosts.

**Does not block:** `<script src="https://cdn.jsdelivr.net/...">` injection in `loadPyodide.web.ts`.

**Does block:** Pyodide's subsequent CDN fetches for stdlib â€” cosmology init fails offline even if script tag partially loads.

### 5.4 Certified release gap summary

A **certified offline shell** would require all execution dependencies local. Today:

| Requirement | Calendar | Cosmology |
|-------------|----------|-----------|
| Engine binary local | âœ“ (when staged) | N/A |
| Scientific package local | N/A (embedded) | âœ— mobile; âœ“ web after build |
| Interpreter runtime local | N/A | âœ— always CDN default |
| Provenance verifiable | âœ“ | Partial (bundle only; not Pyodide) |

---

## 6. Provenance

### 6.1 Witness inventory

| Witness | Schema | Written by | Validates | Participates in UAEC? |
|---------|--------|------------|-----------|---------------------|
| `contract.freeze.lock.json` | `orae-contract-freeze/v1` | `build_wasm_engine.py` | WASM SHA, contract ops, golden/UI | Indirect (WASM SHA source) |
| `aevara_state.lock.json` | `orae-aevara-state/v1` | `write_aevara_state_lock()` | Temporal fingerprint + signature | Via `aevara_state.json` member |
| `.orae-cosmology-bundle-provenance.json` | `orae-cosmology-bundle-provenance/v1` | `build_cosmology_bundle()` | Bundle SHA256 + module count | Via cosmology zip member |
| `uaec_manifest.json` | `orae-uaec/v1` | `assemble_unified_bundle()` | SHA256 of 5 UAEC files | **Is** UAEC |
| `.orae-frontend-provenance.json` | `orae-frontend-provenance/v1` | `write_fpr()` | Frontend tree hash | Release lock chain |
| `.orae-tauri-embed-stamp.json` | `orae-tauri-embed-stamp/v1` | `write_ter()` | Embed vs FPR parity | Release lock chain |
| `release.lock.json` | `orae-release-lock/v1` | `assemble_release_lock()` | Full parity chain | Consumed at web runtime |
| `artifact_snapshot.json` | `orae-artifact-snapshot/v1` | `artifact_integrity_snapshot.py` | Post-build fingerprints | CI |
| `uaec_validation_report.json` | `orae-uaec-validation/v1` | `validate_uaec_export()` | Mirror SHA parity | CI |

### 6.2 UAEC integrity policy

`uaec_manifest.json` integrity block (`uaec.py:69-72`):

- `sha_policy`: `warn_only`
- `cross_env_enforcement`: `false`

UAEC validates file presence and SHA alignment at build time; runtime enforcement varies by mode.

### 6.3 Unmanaged artifacts

| Artifact | Provenance status |
|----------|-------------------|
| Pyodide runtime (`pyodide.js`, `pyodide.wasm`, stdlib) | **No witness, no hash, not in UAEC** |
| `runtime_manifest.json` | Distribution metadata only; not in witness chain |
| `AstroApp/dist/` ephemeral export | Not witnessed |

### 6.4 Version tying (current)

| Link | Mechanism |
|------|-----------|
| WASM â†” freeze lock | `wasm_copy.assert_wasm_matches_freeze_lock()` |
| WASM â†” wasmManifest | Staged SHA written at `stage_mobile_wasm` |
| WASM â†” aevara_state | `wasm_sha256` field; cross-check in `resolveEngineArtifacts` |
| WASM â†” release.lock | `assemble_release_lock()` binds FPR + TER + UAEC SHAs |
| Cosmology bundle â†” provenance | `assert_cosmology_bundle_provenance()` at UAEC validation |
| Cosmology â†” aevara_state | `cosmology_version` field in aevara_state |
| Pyodide â†” cosmology bundle | **No explicit version link** â€” separate version streams |
| Pyodide npm â†” CDN default | Both `0.27.7` by convention; not build-verified |

---

## 7. Ownership Matrix

Ownership follows OBS-1B principles: Runtime executes; substrates compute; Build/UAEC distribute; COSMOLOGY does science.

| Artifact | Producer | Owner | Distributor | Verifier | Consumer |
|----------|----------|-------|-------------|----------|----------|
| `engine.wasm` | `build_wasm_engine.py` | Build / WASM | `stage_mobile_wasm`, UAEC mirrors, `wasm_copy` | freeze lock, UAEC validation, release.lock | `calendarBackend` / WASM substrate |
| `wasmManifest.json` | `stage_mobile_wasm.py` | Build | UAEC mirrors | UAEC validation, runtime identity | `resolveEngineArtifacts` |
| `aevara_state.json` | `write_aevara_state_lock()` | Build / contract | UAEC mirrors | aevara signature, release.lock | `resolveEngineArtifacts` |
| `artifact_pack.json` | `pack_wasm_calendar_artifact.py` | Build / calendar | UAEC copy | freeze lock | WASM (embedded); provenance only at TS |
| `cosmology_bundle.zip` | `build_cosmology_bundle()` | Build / cosmology | UAEC unified; frontend mirror only | cosmology provenance, UAEC validation | Pyodide substrate mount |
| Pyodide runtime | npm / CDN (external) | **Unowned** | **None** | **None** | Pyodide substrate loader |
| `uaec_manifest.json` | `assemble_unified_bundle()` | UAEC / Build | All mirror functions | `validate_uaec_export` | Build gates; optional Metro host |
| `release.lock.json` | `assemble_release_lock()` | Release authority | Copy to frontend assets | `verify_release_lock`, runtime (web) | `resolveEngineArtifacts` (release web) |
| FPR / TER | `write_fpr` / `write_ter` | Build / provenance | Desktop pipeline | `assert_embed_parity`, release.lock | Release certification |
| `COSMOLOGY/**/*.py` | Science source | COSMOLOGY | `build_cosmology_bundle` | Module allowlist | Python via Pyodide |
| Static frontend tree | `build_static_frontend.py` | Build / frontend | `dist/artifacts/frontend` | FPR, purity scan, UAEC mirror validation | Web shell |
| Desktop bundle | `build_tauri_release.py` | Build / desktop | `dist/artifacts/desktop` | TER, release.lock | Tauri shell |

### Subsystem responsibility summary

| Subsystem | Creates | Stages | Verifies | Consumes |
|-----------|---------|--------|----------|----------|
| **Build** | WASM, cosmology zip, witnesses, UAEC | Via mirror functions | Self-checks + gates | â€” |
| **UAEC** | Unified bundle + manifest | Expo, frontend, desktop mirrors | `validate_uaec_export` | â€” |
| **Runtime 1.0** | â€” | â€” | Observes backend health/status | Routes execution only |
| **Calendar backend** | â€” | â€” | â€” | WASM via `resolveEngineArtifacts` |
| **Cosmology backend** | â€” | â€” | â€” | Substrate interface only |
| **Pyodide substrate** | â€” | â€” | â€” | Pyodide runtime + cosmology zip (self-resolved) |
| **Observatory** | â€” | â€” | â€” | Nothing (Runtime client) |
| **Metro UAEC host** | â€” | Serves `/assets/*` in dev | â€” | Dev shell fetch |

---

## 8. Failure Map

### 8.1 Build-time failures

| Failure | Where | Trigger | Effect |
|---------|-------|---------|--------|
| Cargo build failure | `build_wasm_engine.py` | Rust compile error | No WASM; chain stops |
| Freeze lock write failure | `build_wasm_engine.py` | Contract mismatch | `RuntimeError`; no WASM release |
| Missing WASM for staging | `stage_mobile_wasm.py` | No prior WASM build | `FileNotFoundError` |
| UAEC source missing | `assemble_unified_bundle()` | Any of 5 files absent | `FileNotFoundError` |
| Expo export failure | `build_static_frontend.py` | Metro transform / bundle error | Exit before WASM sync + cosmology mirror |
| Export incomplete | `build_static_frontend.py` | Missing HTML routes | Exit before post-export steps |
| Frontend purity failure | `scan_ui_bundle_strict()` | Forbidden strings in bundle | Exit; no FPR |
| WASM freeze mismatch on sync | `wasm_copy` | Staged WASM â‰  freeze lock | Hard-fail |
| UAEC validation failure | `validate_uaec_export()` | Mirror SHA drift, missing files | `RuntimeError`; build fails |
| Release lock assembly failure | `assemble_release_lock()` | FPR/TER/witness chain break | Hard-fail |
| Tauri build failure | `build_tauri_release.py` | Cargo / embed error | No desktop bundle; no release.lock |
| Cosmology bundle build failure | `build_cosmology_bundle()` | IO / zip error | UAEC assembly blocked |

### 8.2 Distribution-time failures

| Failure | Where | Trigger | Effect |
|---------|-------|---------|--------|
| Expo mirror without unified | `mirror_unified_to_expo()` | Skipped assemble step | `FileNotFoundError` |
| Cosmology not in Expo assets | `mirror_unified_to_expo()` design | Always (by design) | Mobile builds lack cosmology zip |
| Frontend mirror skipped | Export failed earlier | Chain ordering | No zip at `/artifacts/pyodide/` |
| aevara_state / wasmManifest drift | Partial rebuild | WASM restaged without aevara refresh | Runtime warn or release-lock fail |
| `dist/` not built | Dev workflow | No `build_project` run | All canonical artifacts absent |

### 8.3 Runtime failures

| Failure | Where | Trigger | User-visible symptom |
|---------|-------|---------|---------------------|
| Missing WASM | `resolveEngineArtifacts` | Asset not bundled / 404 | Calendar ops fail |
| WASM SHA mismatch | `resolveEngineArtifacts` | release mode strict policy | Engine refuse to load |
| Missing release.lock | `resolveEngineArtifacts` | Web release without full build | Policy failure |
| Pyodide CDN unreachable | `loadPyodide.web.ts` | Network / offline | `Failed to load Pyodide from https://cdn.jsdelivr.net/...` |
| Missing cosmology zip | `mountCosmology.web.ts` | 404 on `/artifacts/pyodide/...` | Mount error in cosmology execute |
| Offline fetch guard | Pyodide post-init fetches | release mode + CDN | Cosmology init fails after script load |
| Native cosmology on mobile | Platform resolution | Node loader on RN | Pyodide path non-functional |
| Dev mode API down | `devTransport` | `EXPO_PUBLIC_RUNTIME_MODE=dev` | HTTP errors (separate from distribution) |

### 8.4 Failure ownership

| Layer | Owns failures |
|-------|---------------|
| Build pipeline | Artifact never produced, witness chain break, mirror omission |
| UAEC | Unified assembly, mirror parity |
| Distribution gap | Cosmology zip not in Expo; Pyodide not staged |
| Substrate | Asset lookup, network fetch, mount errors |
| Runtime 1.0 | Routes errors from backends; does not own asset topology |

---

## 9. OBS-3B Readiness

### 9.1 Questions answered (with evidence)

| Question | Answer today |
|----------|--------------|
| **What is a Runtime Bundle today?** | UAEC unified bundle (5 artifacts + manifest). Incomplete for full execution â€” missing Pyodide runtime. |
| **Which artifacts are mandatory?** | UAEC: all 5 members required at build. Runtime execute: WASM + manifests (calendar); Pyodide CDN + cosmology zip (cosmology). |
| **Which are optional?** | `uaec_manifest.json` at runtime; `release.lock.json` (web release only); `artifact_pack.json` at TS runtime (embedded in WASM). |
| **Which are missing from certified release?** | Pyodide runtime (always); cosmology zip on mobile; `release.lock.json` in Expo assets; full `dist/` tree if not built. |
| **Which are network-dependent?** | Pyodide runtime (default CDN); cosmology zip fetch (unless local path exists). |
| **Which are provenance-managed?** | WASM chain, cosmology bundle, UAEC, FPR, TER, release.lock. **Not:** Pyodide runtime. |
| **Who owns each artifact?** | See Â§7 Ownership Matrix. |
| **Who stages each?** | See Â§3.2 Staging matrix. |
| **Who consumes each?** | See Â§4 Runtime Consumption. |

### 9.2 Specification gaps for OBS-3B

OBS-3B should define (not yet specified):

1. **Executable Runtime Bundle** â€” superset of UAEC including engine packages (WASM + Pyodide), scientific packages, metadata, witnesses as one deployable unit.

2. **Runtime Bundle â†’ Substrate handoff** â€” distribution layer resolves bundle location; substrate receives resolved paths, not CDN defaults.

3. **Mandatory vs optional per shell** â€” expo vs web vs desktop vs offline-certified targets.

4. **Pyodide as Engine Package** â€” same provenance treatment as `engine.wasm`, not a special case.

5. **Version witness graph** â€” explicit links between Pyodide version, cosmology bundle version, WASM version, and release.lock.

6. **UAEC evolution** â€” whether UAEC becomes the Runtime Bundle manifest or a member of a larger bundle format.

### 9.3 Recommended OBS-3B document set (proposed â€” not created in OBS-3A)

Per user framing:

| Document | Purpose |
|----------|---------|
| `docs/runtime/RUNTIME_ARTIFACT_SPECIFICATION.md` | What constitutes a complete runtime artifact set |
| `docs/runtime/RUNTIME_DISTRIBUTION_SPECIFICATION.md` | How bundles flow from Build â†’ Shell |
| `docs/runtime/RUNTIME_BUNDLE_FORMAT.md` | Bundle structure, members, layout |
| `docs/runtime/OFFLINE_RUNTIME_REQUIREMENTS.md` | Certified offline shell requirements |
| `docs/runtime/RUNTIME_ASSET_MANIFEST.md` | Manifest schemas and witness binding |

### 9.4 OBS-3 phase mapping (proposed)

| Phase | Scope | OBS-3A status |
|-------|-------|---------------|
| **OBS-3A** | Audit (this document) | **Complete** |
| **OBS-3B** | Runtime Artifact Specification | Ready â€” discovery done |
| **OBS-3C** | Distribution pipeline implementation | Blocked on 3B |
| **OBS-3D** | Runtime loading (substrate consumes bundle) | Blocked on 3B/3C |
| **OBS-3E** | Distribution certification | Blocked on 3D |

---

## 10. Cross-References

| Document | Relationship |
|----------|--------------|
| [OBSERVATORY_BOOTSTRAP_AUDIT.md](./OBSERVATORY_BOOTSTRAP_AUDIT.md) (OBS-1A) | Execution bootstrap findings; asset topology Â§3 |
| [OBSERVATORY_SUBSTRATE_ARCHITECTURE.md](./OBSERVATORY_SUBSTRATE_ARCHITECTURE.md) (OBS-1B) | Substrate interface; distribution principles Â§5 |
| [OBS_2_IMPLEMENTATION_REPORT.md](./OBS_2_IMPLEMENTATION_REPORT.md) | Canonical substrate; OBS-3 scope boundary |
| [RUNTIME_SPECIFICATION.md](../runtime/RUNTIME_SPECIFICATION.md) | Runtime 1.0 (frozen; unchanged by OBS-3A) |
| `buildlib/uaec.py` | UAEC assembly and mirror implementation |
| `buildlib/dist_layout.py` | Canonical artifact paths |

---

## Guiding Principle (Confirmed)

> Before teaching Orae to ship Pyodide, define what it means for Orae to ship **any** runtime engine.

OBS-3A establishes that Orae today ships a **partial** runtime through UAEC (calendar-complete, cosmology-incomplete, Pyodide-external). OBS-3B should specify the **complete** Executable Runtime Bundle so OBS-3Câ€“3E can be mechanical â€” as OBS-2 was for substrate bootstrap.
