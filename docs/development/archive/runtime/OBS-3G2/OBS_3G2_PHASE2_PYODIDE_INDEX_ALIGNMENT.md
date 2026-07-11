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
# OBS-3G2 Phase 2 â€” Pyodide Runtime Bundle Index Contract Alignment

**Phase:** OBS-3G2 Phase 2  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2-B.6.6, OBS-3G2-C, architecture audit  
**Status:** Complete  
**Date:** 2026-07-10

---

## Mission

Make the certified Runtime Bundle physically bootable under the browser/Tauri Pyodide loader by staging the official upstream `indexURL` filesystem contract â€” without changing Runtime 1.0 certification architecture.

---

## Files created

None (assembly correction only).

---

## Files modified

| Path | Change |
|------|--------|
| `buildlib/pyodide_runtime.py` | Stage official index members (`pyodide.js`, `pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`); keep temporary compat aliases (`pyodide.wasm`, extracted `stdlib/`, `wheels/pyodide-lock.json`); provenance covers all files |
| `buildlib/runtime_bundle.py` | Manifest `core_files` + completeness checks include official index members |
| `tests/runtime_bundle/test_runtime_bundle.py` | Assert official index files present |
| `AstroApp/tests/offline/test_offline_expo.ts` | Required layout includes official index files |
| `docs/runtime/RUNTIME_DISTRIBUTION_SPECIFICATION.md` | Document Phase 2 index layout |
| `docs/development/OBS_3G2_PHASE2_PYODIDE_INDEX_ALIGNMENT.md` | This report |

---

## Runtime Bundle identity (post `build_project`)

| Field | Value |
|-------|--------|
| Bundle ID | `20d9a437a2d4c77762a3bb8c5b338d3ae9e075ecbc741bbcb5a526902e3bca0a` |
| Witness digest | `aed39558e510a7e9a59b815917ad22f9e2df9090291f04b9dbb7dc2c73e41e92` |
| Runtime version | `1.0` |

Witness concatenation format and hash algorithm unchanged â€” only membership regenerated after staging correction.

---

## Staged Pyodide index (required)

Under `engines/cosmology/pyodide/`:

| File | Role |
|------|------|
| `pyodide.js` | Official loader entry |
| `pyodide.asm.js` | Dynamic import target (was missing â€” root cause) |
| `pyodide.asm.wasm` | Official WASM name |
| `python_stdlib.zip` | Official stdlib package |
| `pyodide-lock.json` | Official lock at index root |

**Temporary compatibility (still staged + provenanced):**

| File | Role |
|------|------|
| `pyodide.wasm` | Byte copy of `pyodide.asm.wasm` (ResolvedRuntimeBundle handle) |
| `stdlib/**` | Extracted zip (legacy handle / completeness) |
| `wheels/pyodide-lock.json` | Copy of root lock |

B.6.2 no-untracked-files invariant remains enforced.

---

## Validation evidence

| Step | Result |
|------|--------|
| `pytest tests/runtime_bundle/test_runtime_bundle.py` | 7 passed |
| `test_runtime_bundle_verification.ts` | 13/13 PASS |
| `test_runtime_bundle_url_transport.ts` | 6/6 PASS |
| `test_runtime_bundle_equivalence.ts` | 5/5 PASS |
| `preflight_release_build.py` | PASS |
| `build_project.py` | **BUILD_PROJECT_OK** |
| Runtime Certification (in-build) | **PASS** (4 roots) |
| `orae_aevara_launcher.py validate` | **Validation passed** |
| Packaged frontend HTTP HEAD of all 5 index files | **200** |
| Browser `loadPyodide({ indexURL })` against staged frontend export | **PYODIDE_BROWSER_BOOT_OK 3.12.7** |
| Packaged exe present | `dist/artifacts/desktop/tauri/OraeAevara.exe` |

Browser boot used the same `dist/artifacts/frontend` tree Tauri embeds (`frontendDist`), loading:

`/assets/runtime_bundle/engines/cosmology/pyodide/`

â€” the packaged URL contract without Node repair shims.

---

## Deviations

**No architectural changes.**

Only Runtime Bundle assembly corrected to satisfy the upstream Pyodide runtime contract.

Unchanged:

- Witness algorithm (concatenation + SHA-256)
- BundleTransport
- RuntimeBootstrap
- Certification / launcher semantics
- FS â†” URL equivalence model
- Scientific Calendar / Cosmology package bytes (aside from normal rebuild of cosmology zip during full build)

---

## Remaining (optional Phase 3 polish)

1. Manual Observatory UI pass in packaged `OraeAevara.exe` (calendar + cosmology panels).
2. Later: retire temporary `pyodide.wasm` / extracted `stdlib/` / wheels lock aliases once all handles point at official names.
3. OBS-3G2-D documentation / UAEC retirement may proceed after operator confirms packaged Observatory boot.
