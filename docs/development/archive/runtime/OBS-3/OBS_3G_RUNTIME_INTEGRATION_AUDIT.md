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
# OBS-3G â€” Runtime Integration Audit & Build Pipeline Migration Plan

**Phase:** OBS-3G1 (Audit)  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Audit complete â€” implementation deferred to OBS-3G2  
**Date:** 2026-07-09

## Executive summary

Runtime 1.0 (OBS-3A through OBS-3F) is **frozen and certified**. The TypeScript execution path is correct: `Runtime Bundle â†’ Shell Bootstrap â†’ Witness Verification â†’ Attestation â†’ RuntimeKernel`.

The **Python build and launcher layer** still encodes pre-OBS-3 assumptions:

- UAEC as runtime â€œsource of truthâ€
- Direct ownership of `AstroApp/assets/wasm/` and `/assets/wasm/` web mirrors
- Missing `runtime_layout.py` (launcher broken)
- Duplicate writers to the same legacy WASM path (observed Windows `Errno 22` during `build_project.py`)
- Post-build validation that checks legacy layout, not `runtime_bundle/`

OBS-3G2 should **re-orchestrate build scripts around `RuntimeBundleBuilder`** without changing Runtime behavior, bundle schema, witnesses, or certification semantics.

---

## Architectural rule (target state)

```
Runtime Bundle Builder (buildlib/runtime_bundle.py)
        â”‚
        â–¼
Runtime Bundle (dist/runtime_bundle/ â†’ shell mirrors)
        â”‚
        â–¼
Shell Bootstrap (RuntimeBootstrap.ts)
        â”‚
        â–¼
RuntimeKernel
```

No Python script should **own** runtime execution layout. Python may **produce** bundle artifacts and **stage** shell copies. Legacy UAEC mirrors remain **development/testing compatibility only**.

---

## Files audited

### `scripts/build/` (16 files)

| File | Role | OBS-3 alignment |
|------|------|-----------------|
| `build_project.py` | Production orchestrator | Partial â€” calls `assemble_runtime_bundle()` but still UAEC-first messaging and legacy mirrors |
| `assemble_runtime_bundle.py` | Bundle assembly CLI | âœ“ Aligned |
| `build_wasm_engine.py` | Canonical WASM build | âœ“ Source artifact (feeds bundle) |
| `stage_mobile_wasm.py` | Copy WASM â†’ `AstroApp/assets/wasm/` | Legacy â€” conflicts with `mirror_unified_to_expo()` |
| `assemble_uaec.py` | UAEC assemble + expo mirror | Legacy intermediate + mirror |
| `build_static_frontend.py` | Expo web export | Mixed â€” stages runtime bundle **and** legacy UAEC/pyodide mirrors |
| `build_pyodide_cosmology_bundle.py` | Cosmology zip | âœ“ Bundle input |
| `build_tauri_release.py` | Desktop build | Not fully audited (invokes tauri_bundle) |
| `tauri_bundle.py` | Desktop staging | Legacy `mirror_unified_to_desktop()` |
| `pack_wasm_calendar_artifact.py` | Calendar pack | âœ“ Bundle input |
| `export_transport_constants.py` | WASM constants | âœ“ Build support |
| `build_release_all.py` | Deprecated alias | Wrapper only |

### `scripts/dev/` (18 files)

| File | Role | OBS-3 alignment |
|------|------|-----------------|
| `orae_aevara_launcher.py` | Product launcher | **Broken** â€” imports missing `runtime_layout`; validates legacy WASM paths |
| `preflight_release_build.py` | Release preflight | Process/lock only â€” no runtime bundle or certification checks |
| `generate_aevara_state.py` | State generation | âœ“ UAEC/bundle input |
| Other dev scripts | Contract/golden/purity | Adjacent â€” not runtime layout owners |

### `scripts/runtime/`

**Does not exist.** Historical tests reference `scripts.runtime_layout` (see `_archive/`).

### `scripts/install/`

**Does not exist.** Installer pipeline V1 retired (`_archive/installer_pipeline_v1/`).

### Root wrappers & related

| File | Notes |
|------|-------|
| `scripts/build_project.py` | Wrapper â†’ `scripts/build/build_project.py` |
| `scripts/orae_aevara_launcher.py` | Wrapper â†’ `scripts/dev/orae_aevara_launcher.py` |
| `scripts/preflight_release_build.py` | Wrapper â†’ `scripts/dev/preflight_release_build.py` |
| `scripts/stage_mobile_wasm.py` | Wrapper â†’ `scripts/build/stage_mobile_wasm.py` |
| `scripts/certify_runtime.py` | âœ“ Poetry â†’ `npm run certify-runtime` (OBS-3F) |

### `buildlib/` (runtime-relevant)

| Module | Role |
|--------|------|
| `runtime_bundle.py` | **Authoritative** Runtime Bundle builder (OBS-3C) |
| `dist_layout.py` | Canonical path constants including `RUNTIME_BUNDLE`, shell destinations |
| `uaec.py` | UAEC assembly + legacy shell mirrors |
| `validate_uaec_export.py` | UAEC mirror validation (no runtime_bundle checks) |
| `wasm_copy.py` | Legacy frontend WASM tree sync |
| `pyodide_runtime.py` | Pyodide staging for bundle |

### `scripts/audit/`

| File | Role | Gap |
|------|------|-----|
| `validate_artifacts.py` | Post-build structure check | Validates `assets/wasm/`, `artifacts/pyodide/` â€” **not** `runtime_bundle/` |
| `run_aevara_execution_certification.py` | Execution cert | UAEC path assumptions |
| `artifact_forensics.py` | Forensics graph | Documents legacy multi-copy WASM graph |

### TypeScript (reference only â€” frozen)

| Area | Status |
|------|--------|
| `RuntimeBootstrap.ts` | âœ“ Resolves bundle, verifies, attests |
| `OfflineCertification.ts` | âœ“ OBS-3E harness |
| `RuntimeCertification.ts` | âœ“ OBS-3F registry/attestation |
| `npm run certify-runtime` | âœ“ Single certification gate |

---

## 1. `runtime_layout` usage

### Where it lived

| Location | Status |
|----------|--------|
| `scripts/runtime_layout.py` | **Retired / missing** from active tree |
| `_archive/experimental_builds/scripts/runtime_layout.py` | Archived copy only |
| `tests/historical/test_runtime_layout.py` | Still imports `scripts.runtime_layout` |
| `tests/historical/test_linux_runtime_layout.py` | Still imports `scripts.runtime_layout` |

### Current breakage

`scripts/dev/orae_aevara_launcher.py` line 31:

```python
from runtime_layout import (ARTIFACT_ID, PRODUCT_VERSION, ...)
```

`sys.path` is set to `scripts/dev/`, but **`runtime_layout.py` is not present there**. Confirmed failure:

```
ModuleNotFoundError: No module named 'runtime_layout'
```

(Documented in terminal session during `poetry run python scripts/orae_aevara_launcher.py validate`.)

### Runtime Bundle replacement

`runtime_layout.RuntimeLayout` resolved:

- `static_frontend_dir` â†’ `package_root/frontend/dist`
- `artifact_dir` â†’ Python CALENDAR artifact models (FastAPI dev path)
- WASM readiness â†’ `frontend/dist/assets/wasm/engine.wasm`

**Runtime 1.0 replacement for release/desktop:**

| Legacy `runtime_layout` concern | Runtime 1.0 owner |
|--------------------------------|-------------------|
| Static UI pages | `dist/artifacts/frontend/` (build output) |
| WASM for release | `â€¦/assets/runtime_bundle/engines/calendar/engine.wasm` |
| Cosmology | `â€¦/assets/runtime_bundle/engines/cosmology/` |
| Shell bootstrap | `RuntimeBootstrap.ts` (not Python launcher) |

### Recommendation

| Action | Category |
|--------|----------|
| Replace launcher path resolution with `buildlib.dist_layout` + explicit runtime bundle paths | **replace** |
| Do **not** restore full embedded-Python `runtime_layout` modes without archival justification | **remove** (dead modes) |
| Optional thin `scripts/dev/runtime_layout_compat.py` re-exporting `dist_layout` + bundle paths for launcher-only | **compatibility only** |

---

## 2. `engine.wasm` staging & `AstroApp/assets/wasm/engine.wasm`

### Observed failure (Windows)

During `poetry run python scripts/build_project.py`:

```
MOBILE_WASM_STAGE_OK
UAEC unified bundle -> dist/artifacts/unified
BUILD_PROJECT_FAILED: [Errno 22] Invalid argument: '...\AstroApp\assets\wasm\engine.wasm'
```

`stage_mobile_wasm.py` **succeeds** (writes the file). Failure occurs on the **next step**: `mirror_unified_to_expo()` copying unified WASM to the **same path**.

### Ownership today (conflict)

| Path | Writers | Readers |
|------|---------|---------|
| `dist/artifacts/wasm/engine.wasm` | `build_wasm_engine.py` | UAEC assemble, bundle builder |
| `AstroApp/assets/wasm/engine.wasm` | **`stage_mobile_wasm.py`** AND **`mirror_unified_to_expo()`** | Legacy Metro/UAEC discovery, UAEC `source_paths()` |
| `AstroApp/assets/runtime_bundle/engines/calendar/engine.wasm` | `RuntimeBundleBuilder` (from unified) | **Certified runtime** |
| `dist/artifacts/frontend/assets/wasm/engine.wasm` | `build_static_frontend` wasm_copy, `mirror_unified_to_frontend_assets` | Legacy web discovery |
| `dist/artifacts/frontend/assets/runtime_bundle/â€¦` | `RuntimeBundleBuilder.stage WEB` | **Certified web runtime** |

### Should `AstroApp/assets/wasm/` still exist?

| Mode | Answer |
|------|--------|
| **Certified** | **No** â€” certified path is `assets/runtime_bundle/` only |
| **Development / Metro** | **Yes (compat)** â€” `resolveEngineArtifacts` UAEC fallback, Expo legacy layout |
| **Build pipeline** | Should be **derived once**, not double-written |

### Root cause hypothesis (Errno 22)

1. **Duplicate write**: same destination written twice in one build (`stage_mobile_wasm` then `mirror_unified_to_expo`).
2. **Windows file lock**: Metro, IDE, antivirus, or indexer holding `engine.wasm` between copies.
3. **Same-file copy**: `shutil.copy2(src, dest)` when dest already open/locked.

### Recommendation

| Action | Category |
|--------|----------|
| Document single authoritative writer for legacy expo wasm (pick one: UAEC mirror **or** stage_mobile_wasm) | **replace** |
| Certified builds should not require legacy path population | **replace** |
| Keep `AstroApp/assets/wasm/` generation as **dev/testing shim** sourced from bundle or unified, not parallel pipelines | **compatibility only** |
| Use atomic replace (write temp + rename) in OBS-3G2 for Windows robustness | **replace** |

---

## 3. `build_project.py` orchestration audit

### Current sequence

```
1. build_wasm_engine.py
2. stage_mobile_wasm.py          â† legacy expo wasm
3. build_cosmology_bundle()
4. assemble_unified_bundle()     â† UAEC intermediate
5. mirror_unified_to_expo()      â† legacy expo mirror (DUPLICATE wasm write)
6. assemble_runtime_bundle()
7. stage_all_shell_bundles()
8. build_static_frontend.py      â† legacy wasm sync + runtime bundle web stage + UAEC mirror
9. mirror_unified_to_frontend_assets()
10. build_tauri_release + mirror_unified_to_desktop()
11. release.lock assembly
12. validate_uaec_export + validate_artifacts
```

### Obsolete assumptions

| Assumption | Evidence | Severity |
|------------|----------|----------|
| UAEC is â€œsource of truthâ€ | Final print: `dist/artifacts/unified/ (UAEC source of truth)` | **High** â€” contradicts Runtime 1.0 |
| `stage_mobile_wasm` required before UAEC | `source_paths()` reads `AstroApp/assets/wasmManifest.json` | **Medium** â€” ordering coupling |
| Legacy expo mirror required for production | Steps 2+5 before bundle | **High** â€” duplicate ownership |
| Frontend needs `/assets/wasm/` **and** `/assets/runtime_bundle/` | `build_static_frontend` does both | **Medium** â€” certified needs bundle only |
| Post-build validation is UAEC-centric | `validate_uaec_export()` not bundle witness | **Medium** |
| No invocation of `npm run certify-runtime` | Certification is separate manual/CI step | **Low** â€” integration gap |

### Target orchestration (OBS-3G2 proposal)

```
build_wasm_engine + cosmology + calendar inputs
        â†“
assemble_unified_bundle (build intermediate only)
        â†“
assemble_runtime_bundle + stage_all_shell_bundles  â† authoritative
        â†“
build_static_frontend (export + copy runtime_bundle only)
        â†“
tauri / desktop mirror runtime_bundle
        â†“
optional: legacy UAEC mirrors (development profile only)
        â†“
npm run certify-runtime (or subset) + artifact validation
```

---

## 4. `orae_aevara_launcher.py` audit

### Current assumptions

- Imports **`runtime_layout`** (missing â†’ **broken**)
- Release validation: `frontend/dist/assets/wasm/engine.wasm` exists
- Does **not** reference:
  - `ResolvedRuntimeBundle`
  - `RuntimeBootstrap`
  - `assets/runtime_bundle/`
  - `dist/runtime_certification/`

### Dev vs release

| Mode | Behavior | Runtime 1.0 fit |
|------|----------|-----------------|
| `dev` | FastAPI + static frontend | OK for Observatory â€” not certified runtime path |
| `release` | Tauri + WASM assets check | Checks **legacy** wasm path only |

### Recommendation

| Action | Category |
|--------|----------|
| Fix import breakage (minimal compat module or dist_layout) | **replace** (required for launcher to run) |
| Release validate: check `assets/runtime_bundle/manifest.json` + witness file | **replace** |
| Do not embed RuntimeBootstrap in Python â€” launcher validates **artifacts**, app bootstraps in TS | **preserve** |
| Calendar Python artifact checks remain dev/API scope | **preserve** |

---

## 5. Preflight scripts

### `preflight_release_build.py`

**Does today:**

- Stop desktop shells, dev API, static servers
- Verify frontend export directory not locked

**Does not:**

- Verify runtime bundle presence or witness
- Run `certify-runtime` or OBS-3DF checks
- Replace legacy UAEC validation

### Recommendation

| Action | Category |
|--------|----------|
| Add optional check: `AstroApp/assets/runtime_bundle/manifest.json` exists | **replace** |
| Add optional witness freshness hint (non-fatal warn) | **replace** |
| Invoke `npm run certify-runtime -- --skip-suites` for registry-only gate (optional flag) | **replace** |
| Keep process-lock behavior | **preserve** |

Runtime Bundle verification **supplements** but does not fully replace preflight (orthogonal concerns: locks vs integrity).

---

## 6. Distribution ownership matrix

| Directory | Intended owner (Runtime 1.0) | Current writers | Conflict? |
|-----------|------------------------------|-----------------|-----------|
| `dist/artifacts/wasm/` | WASM build | `build_wasm_engine.py` | âœ“ Single |
| `dist/artifacts/unified/` | UAEC assembler (intermediate) | `assemble_unified_bundle()` | âœ“ Single â€” **not** runtime owner |
| `dist/runtime_bundle/` | Runtime Bundle Builder | `RuntimeBundleBuilder` | âœ“ Canonical |
| `AstroApp/assets/runtime_bundle/` | Runtime Bundle Builder (expo shell) | `stage_all_shell_bundles` | âœ“ Certified expo root |
| `dist/artifacts/frontend/assets/runtime_bundle/` | Runtime Bundle Builder (web) | `stage_shell_bundle WEB` | âœ“ |
| `dist/artifacts/desktop/assets/runtime_bundle/` | Runtime Bundle Builder (desktop) | `stage_shell_bundle DESKTOP` | âœ“ |
| `dist/runtime_certification/` | `npm run certify-runtime` | OBS-3F gate | âœ“ Output-only |
| `certification_vectors/` | certify-runtime `--update-vectors` | Frozen reference | âœ“ |
| `AstroApp/assets/wasm/` | **Legacy (dev)** | `stage_mobile_wasm` + `mirror_unified_to_expo` | **âš  Dual write** |
| `AstroApp/assets/wasmManifest.json` | **Legacy (dev)** | `stage_mobile_wasm` + UAEC mirror | **âš  Dual source** |
| `dist/artifacts/frontend/assets/wasm/` | **Legacy (dev/discovery)** | wasm_copy + UAEC mirror | Parallel to bundle |
| `dist/artifacts/frontend/artifacts/pyodide/` | **Legacy discovery** | `mirror_cosmology_bundle_to_export` | Certified uses bundle pyodide |

**Rule:** For certified production, **`runtime_bundle/` is the only runtime layout owner.** All other paths are compatibility mirrors and must be explicitly labeled as such in build scripts.

---

## Legacy Runtime assumptions discovered

1. **UAEC as runtime source of truth** â€” still printed and validated post-build.
2. **Dual WASM staging to `AstroApp/assets/wasm/`** â€” `stage_mobile_wasm` + `mirror_unified_to_expo`.
3. **Launcher depends on retired `runtime_layout.py`** â€” active tree broken.
4. **Release readiness = legacy `/assets/wasm/engine.wasm`** â€” not runtime bundle manifest.
5. **`validate_artifacts.py` enforces legacy frontend layout** â€” `assets/wasm/`, `artifacts/pyodide/`.
6. **`build_static_frontend` triple-stages** â€” Expo export, legacy wasm tree, runtime bundle, UAEC mirror.
7. **UAEC `source_paths()` reads expo-staged manifest** â€” build order dependency on legacy staging.
8. **Historical tests import missing `scripts.runtime_layout`** â€” non-blocking for production but CI noise if run.
9. **Execution certification scripts** (`run_aevara_execution_certification.py`) probe UAEC URLs not bundle URLs.
10. **Build graph docs** (`BUILD_GRAPH.md`) may predate OBS-3C bundle-first ownership (not re-audited line-by-line).

---

## Runtime Bundle violations

Scripts that **bypass** or **undermine** bundle-as-canonical:

| Violation | Script | Impact |
|-----------|--------|--------|
| Treats UAEC mirrors as production runtime | `build_project.py`, `validate_uaec_export.py` | Certified app ignores these when policy=certified |
| Writes runtime files outside bundle after bundle assembly | `mirror_unified_to_*`, `stage_mobile_wasm` | Drift risk; Windows copy failures |
| Validates legacy paths only | `validate_artifacts.py` | False confidence if bundle ok but legacy missing |
| Launcher validates legacy wasm only | `orae_aevara_launcher.py` | Release gate doesn't prove bundle |
| Forensics/cert scripts assume `/assets/wasm/` URLs | audit execution certification | Misaligned with offline certified path |

**Note:** TypeScript certified path is correct (OBS-3E proved independence). Violations are **build/ops layer only**.

---

## Compatibility shims still required

| Shim | Reason | Keep? |
|------|--------|-------|
| `assemble_unified_bundle()` | Input assembler for `RuntimeBundleBuilder._ensure_unified()` | **Yes** â€” build intermediate |
| `stage_mobile_wasm.py` | Metro/dev UAEC fallback, manifest generation | **Yes** â€” dev/testing |
| `mirror_unified_to_*` | Legacy discovery paths in development policy | **Yes** â€” gated in TS, not in certified |
| `build_static_frontend` legacy wasm sync | Old static URLs / purity scans | **Yes** until web fully bundle-only |
| `UAEC_PATHS` in TS | Development calendar discovery | **Yes** â€” policy gated |
| `PYODIDE_INDEX_URL` / repo walk | Development cosmology | **Yes** â€” policy gated |
| `runtime_layout` (minimal) | Launcher path resolution only | **Replace with dist_layout compat** |

---

## Required migrations (OBS-3G2 backlog)

| ID | Finding | Action | Priority |
|----|---------|--------|----------|
| G2-1 | Missing `runtime_layout` | Replace launcher imports with `buildlib.dist_layout` + bundle path helpers | **P0** |
| G2-2 | `build_project` duplicate wasm write | Remove redundant step; single writer to legacy expo wasm | **P0** |
| G2-3 | Windows `Errno 22` on wasm copy | Atomic replace + retry; avoid same-file double copy | **P0** |
| G2-4 | UAEC labeled â€œsource of truthâ€ | Update messaging; unified = **build input**, bundle = **runtime output** | **P1** |
| G2-5 | `validate_artifacts` ignores `runtime_bundle/` | Add manifest, witness, parity checks | **P1** |
| G2-6 | `build_static_frontend` redundant mirrors | Stage runtime bundle first; legacy mirrors behind `--legacy-uaec-mirror` flag | **P1** |
| G2-7 | Preflight lacks bundle checks | Add manifest/witness presence (+ optional certify hook) | **P2** |
| G2-8 | `build_project` post-build | Call `npm run certify-runtime` or Python wrapper after assembly | **P2** |
| G2-9 | Launcher release validation | Check `runtime_bundle/manifest.json` + `witnesses/bundle_manifest.sha256` | **P2** |
| G2-10 | Audit scripts UAEC URLs | Add parallel bundle-path probes; mark UAEC as legacy | **P3** |
| G2-11 | Historical layout tests | Skip or point to archive; do not restore full embedded layout | **P3** |
| G2-12 | `BUILD_GRAPH.md` update | Document bundle-first pipeline | **P3** |

**Explicitly out of scope for OBS-3G2:**

- Runtime ABI, RuntimeKernel, bundle schema, witness algorithm
- Removing development discovery from TypeScript
- Cryptographic signing (OBS-3E+)

---

## Recommended OBS-3G2 implementation plan

### Phase G2-A â€” Unblock builds (P0)

1. Fix launcher import (`dist_layout` compat module).
2. Reorder `build_project.py`: drop duplicate wasm staging **or** skip `mirror_unified_to_expo` when `stage_mobile_wasm` already ran.
3. Harden file copy (temp + replace) in `buildlib/uaec.py` mirror functions.

### Phase G2-B â€” Bundle-first orchestration (P1)

1. Refactor `build_project.py` comments and final summary to name `dist/runtime_bundle/` and shell mirrors as runtime outputs.
2. Make `assemble_runtime_bundle()` the mandatory gate before frontend/tauri staging.
3. Extend `validate_artifacts.py` with runtime bundle section (manifest, witness, shell parity).
4. Add `--legacy-uaec-mirror` flag default **on** for transition; default **off** in release profile later.

### Phase G2-C â€” Certification integration (P2)

1. Wire `scripts/certify_runtime.py` into `build_project.py` (optional env `ORAE_SKIP_CERTIFY=1` for dev).
2. Extend preflight with bundle manifest check.
3. Update launcher release validation for bundle artifacts.

### Phase G2-D â€” Documentation & cleanup (P3)

1. Update `BUILD_GRAPH.md` with OBS-3G ownership diagram.
2. Mark legacy paths in forensics/audit scripts.
3. Archive or skip historical `runtime_layout` tests.

---

## Success criteria (OBS-3G1)

| Criterion | Status |
|-----------|--------|
| Files audited | âœ“ See tables above |
| Legacy assumptions documented | âœ“ |
| Ownership conflicts identified | âœ“ Dual wasm write, parallel legacy/bundle trees |
| Runtime Bundle violations listed | âœ“ |
| Compatibility shims identified | âœ“ |
| OBS-3G2 migration plan | âœ“ G2-A through G2-D |
| No Runtime behavior changes in this phase | âœ“ Audit only |

---

## Guiding principle

Runtime 1.0 **proved** the execution chain in TypeScript. OBS-3G **aligns the build factory** with that proof so operators cannot accidentally ship discovery-era layouts while believing they shipped a certified runtime.

```
OBS-3C  created the bundle
OBS-3DE connected bootstrap
OBS-3DF proved integrity
OBS-3E  proved independence
OBS-3F  hardened certification
OBS-3G  aligns the build pipeline  â† this audit
OBS-3G2 implements the alignment
```
