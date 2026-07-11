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
# OBS-3G2 Phase 5 â€” Runtime Compatibility Retirement

**Phase:** OBS-3G2 Phase 5  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2 Phase 4 complete  
**Status:** Complete  
**Date:** 2026-07-11

---

## Mission

Retire every temporary compatibility layer retained during Runtime migration, leaving Runtime 1.0 with a single canonical Runtime Bundle layout.

No witness algorithm, BundleTransport, RuntimeBootstrap, certification pipeline, launcher, browser-boot semantics, or scientific package byte changes.

---

## Compatibility layers retired

| Retired | Canonical replacement |
|---------|------------------------|
| `pyodide.wasm` | `pyodide.asm.wasm` only |
| `wheels/pyodide-lock.json` | `pyodide-lock.json` at index root |
| Extracted `stdlib/` tree | `python_stdlib.zip` only |
| Empty / mirror `wheels/` directory | Removed |
| `ensureNodeBundleIndexLayout()` repair copies | `assertCanonicalNodeBundleIndex()` â€” assert-only, no copy |

---

## Files modified

| Path | Change |
|------|--------|
| `buildlib/runtime_bundle_contract.py` | Canonical-only contract; forbidden files/dirs; index-only `core_files` |
| `buildlib/runtime_bundle_validator.py` | Validate canonical layout; reject retired artifacts; exact `core_files` match |
| `buildlib/pyodide_runtime.py` | Stage official index only; provenance lists index members only |
| `buildlib/runtime_bundle.py` | Resolve handles â†’ `pyodide.asm.wasm` + `python_stdlib_zip`; drop `wheels_dir` / `stdlib_dir` |
| `AstroApp/src/runtime/bootstrap/ResolvedRuntimeBundle.ts` | Same handle layout (hardlinked under `wasm/pyodide_bridge` where applicable) |
| `AstroApp/pyodide_bridge/runtimePackage.ts` | Drop `stdlibDir` / `wheelsDir`; add `pythonStdlibZip` |
| `AstroApp/pyodide_bridge/platform/loadPyodide.node.ts` | Remove repair helper; assert canonical index |
| `AstroApp/tests/runtime_invariants/contract_constants.ts` | Canonical + forbidden lists |
| `AstroApp/tests/runtime_invariants/contract.ts` | Reject compat artifacts; assert Node has no repair |
| `AstroApp/tests/test_cosmology_runtime_bundle_injection.ts` | Canonical handles |
| `AstroApp/tests/offline/test_offline_expo.ts` | Require index; forbid compat paths |
| `tests/runtime_bundle/test_runtime_bundle.py` | Assert compat absent |
| `tests/runtime_bundle/test_runtime_bundle_contract.py` | Replace alias tests with retirement rejection tests |

## Files removed (from staged Runtime Bundle)

Under every Runtime Bundle root (`dist/runtime_bundle`, Expo/web/desktop stages):

- `engines/cosmology/pyodide/pyodide.wasm`
- `engines/cosmology/pyodide/stdlib/**` (entire extracted tree)
- `engines/cosmology/pyodide/wheels/**`

---

## Runtime Bundle simplifications

Canonical Pyodide tree after Phase 5:

```
engines/cosmology/pyodide/
  pyodide.js
  pyodide.asm.js
  pyodide.asm.wasm
  python_stdlib.zip
  pyodide-lock.json
  pyodide_runtime_provenance.json
```

One Runtime Bundle Â· one layout Â· one manifest Â· one witness Â· one provenance chain Â· one browser boot path Â· one launcher path Â· one bootstrap path.

---

## Manifest changes

`engines.cosmology.interpreter.core_files` is exactly:

```json
[
  "pyodide.js",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  "pyodide-lock.json"
]
```

No duplicate representations of the same logical asset.

---

## Provenance changes

`pyodide_runtime_provenance.json` `files` lists only the five official index members (plus the provenance file itself remains untracked in `files` and is expected by tree assert as the provenance sidecar).

Witness / Bundle ID regenerated because membership changed (algorithm unchanged).

Example post-Phase-5 identity (local rebuild):

- Bundle identity: `33450a6cfdf6465bb30c9b67b575231a771c7ec27359511d1e959f6556a15452`
- Witness: `d57924aac8028b74de823532fb9ffaf084a26ba6407e48b91a18843ab5490289`

---

## Runtime Invariants updated

Phase 4 suite now:

- Asserts retired files/dirs are **absent**
- Asserts `core_files` equals official index exactly
- Asserts provenance lists index members only
- Asserts `ensureNodeBundleIndexLayout` is gone and Node loader does not `copyFile`

**Result:** `PASS 31 / 31`

---

## Validation results

| Gate | Result |
|------|--------|
| Runtime Contract Validation | PASS |
| Runtime Certification (all shells) | PASS |
| Launcher â†” Bootstrap parity | PASS (2/2) |
| Runtime Invariants | PASS 31 / 31 |
| Browser Cold Boot | `PYODIDE_BROWSER_BOOT_OK 3.12.7` |
| `tests/runtime_bundle/test_runtime_bundle_contract.py` | 12 passed |
| `tests/runtime_bundle/test_runtime_bundle.py` | 7 passed |

---

## Deviations from Runtime 1.0 architecture

**None** for algorithms / transport / bootstrap / certification / launcher / browser-boot semantics / scientific package bytes.

**Expected identity churn:** Bundle ID and witness digest changed solely because retired membership was removed from the tree and provenance. Calendar package bytes and Cosmology package bytes unchanged.

**Resolved handle schema:** `stdlib_dir` / `wheels_dir` replaced by `python_stdlib_zip`; `pyodide_wasm` now points at `pyodide.asm.wasm`. Distribution infrastructure only â€” loaders continue to use `indexDir` / `loadPyodide({ indexURL })`.

---

## Remaining work

| Phase | Purpose |
|-------|---------|
| **OBS-3G2 Phase 6** | Runtime Architecture Lock â€” freeze docs; declare Runtime 1.0 frozen |
| **OBS-3G2 Phase 7** | Runtime Release Certificate â€” `runtime_release_certificate.json` + `.md` |
| **OBS-3G2-D** | Documentation / UAEC retirement |

Scientific behavior remains byte-for-byte identical.
