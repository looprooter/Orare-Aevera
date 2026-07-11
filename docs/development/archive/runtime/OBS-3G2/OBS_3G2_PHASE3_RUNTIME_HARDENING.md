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
# OBS-3G2 Phase 3 â€” Runtime Contract Hardening

**Phase:** OBS-3G2 Phase 3  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2 Phase 2 (Pyodide index contract aligned)  
**Status:** Complete  
**Date:** 2026-07-10

---

## Mission

Harden the Runtime Bundle so a build cannot certify successfully yet fail to boot for a missing runtime asset.

No scientific behavior changes. No witness algorithm changes. No BundleTransport / RuntimeBootstrap / Pyodide loader redesign.

---

## Contracts introduced

**Module:** `buildlib/runtime_bundle_contract.py`

Single source of truth for:

| Concern | Definition |
|---------|------------|
| Directory layout | `engines/calendar`, `engines/cosmology`, `engines/cosmology/pyodide`, `witnesses` |
| Pyodide index required | `pyodide.js`, `pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json` |
| Compatibility aliases | `pyodide.wasm` â†’ `pyodide.asm.wasm`; `wheels/pyodide-lock.json` â†’ `pyodide-lock.json` |
| Compat dirs | non-empty `stdlib/` |
| Manifest `core_files` | derived via `pyodide_manifest_core_files()` |

No handwritten duplicate lists elsewhere â€” staging and completeness import this module.

---

## Validators

**Module:** `buildlib/runtime_bundle_validator.py`

`validate_runtime_bundle_contract(bundle_root, require_witness=...)`

Checks (structure only â€” **no hashing**):

- required files / directories
- Pyodide index members
- alias byte identity
- non-empty compat dirs
- manifest engines / core_files consistency
- provenance file presence

Failures raise `RuntimeBundleContractError` with a **specific** reason (e.g. `Pyodide index contract missing: pyodide.asm.js`).

---

## New certification stages

| Stage | When | Gate |
|-------|------|------|
| Runtime Contract Validation | After `generate_manifest()`, **before** `bind_witnesses()` | Abort assemble / refuse bind |
| Post-bind completeness | After bind (via contract + provenance/SHA drift checks) | Abort assemble |
| Runtime Certification (G2-C) | After shell stage / release.lock | Identity + integrity |
| Browser cold-boot | After Runtime Certification | `PYODIDE_BROWSER_BOOT_OK` |

Browser boot entrypoints:

- `AstroApp/scripts/certify_pyodide_browser_boot.ts`
- `scripts/certify_pyodide_browser_boot.py`

Serves staged frontend (or canonical bundle), launches system Edge/Chrome via `playwright-core`, runs `loadPyodide({ indexURL })`.

Bypass (local only): `ORAE_SKIP_BROWSER_BOOT=1`

---

## Build pipeline order (enforced)

```
assemble Runtime Bundle members
        â†“
generate manifest.json
        â†“
Runtime Contract Validation   â† NEW (pre-bind)
        â†“
bind witnesses
        â†“
post-bind completeness (contract + provenance)
        â†“
stage shells
        â†“
(frontend / desktop packaging)
        â†“
Runtime Certification (G2-C)
        â†“
browser cold-boot             â† NEW
        â†“
artifact validation
        â†“
BUILD_PROJECT_OK
```

`bind_witnesses()` independently refuses to run if contract validation fails.

---

## Regression protections

`tests/runtime_bundle/test_runtime_bundle_contract.py`:

| Case | Expected |
|------|----------|
| missing `pyodide.asm.js` | specific FAIL |
| missing `python_stdlib.zip` | specific FAIL |
| missing `pyodide-lock.json` | specific FAIL |
| missing `pyodide.asm.wasm` | specific FAIL |
| alias byte mismatch | specific FAIL |
| malformed manifest | specific FAIL |
| missing calendar dir | specific FAIL |
| bind with broken contract | refuses bind |
| pre-bind without witness | OK; post-bind requires witness |

---

## Architectural rationale

Phase 2 fixed the missing Pyodide index layout. Phase 3 makes that class of failure **structurally impossible** to ship:

1. **Contract** â€” semantic completeness before hashing  
2. **Boot** â€” executable proof the browser loader can initialize  
3. **Single source of truth** â€” one definition of required members  

Identity / integrity / provenance remain unchanged. Boot and contract close the â€œcert PASS / startup FAILâ€ gap.

---

## Files created

| Path | Role |
|------|------|
| `buildlib/runtime_bundle_contract.py` | Canonical contract |
| `buildlib/runtime_bundle_validator.py` | Structural validator |
| `AstroApp/scripts/certify_pyodide_browser_boot.ts` | Browser cold-boot |
| `scripts/certify_pyodide_browser_boot.py` | Build entry wrapper |
| `tests/runtime_bundle/test_runtime_bundle_contract.py` | Regression suite |
| `docs/development/OBS_3G2_PHASE3_RUNTIME_HARDENING.md` | This report |

## Files modified

| Path | Change |
|------|--------|
| `buildlib/pyodide_runtime.py` | Import index/aliases from contract |
| `buildlib/runtime_bundle.py` | Pre-bind validate; contract-driven completeness; refuse bind on FAIL |
| `scripts/build/build_project.py` | Browser cold-boot after certification |
| `tests/runtime_bundle/test_runtime_bundle.py` | Match new completeness error text |
| `AstroApp/package.json` | `playwright-core` devDependency (browser gate) |

---

## Validation evidence

| Check | Result |
|-------|--------|
| `pytest tests/runtime_bundle/` | **18 passed** |
| `python scripts/certify_pyodide_browser_boot.py` | **PYODIDE_BROWSER_BOOT_OK 3.12.7** |

---

## Deviations

**No architectural redesign.** Witness algorithm, BundleTransport, RuntimeBootstrap, and scientific outputs unchanged.

---

## Remaining work before OBS-3G2-D

| Phase | Work |
|-------|------|
| **4** | Runtime invariants suite (permanent regression wall) |
| **5** | Remove legacy compat (`pyodide.wasm`, extracted stdlib, wheels lock, Node repair helpers) |
| **6** | Runtime architecture lock / freeze docs |
| **D** | UAEC retirement / documentation consolidation |

Optional: full `build_project` cycle with browser gate in-line (already wired).
