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
# OBS-3G2 Phase 4 â€” Runtime Invariants Suite

**Phase:** OBS-3G2 Phase 4  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2 Phase 3 complete  
**Status:** Complete  
**Date:** 2026-07-11

---

## Mission

Create a permanent Runtime Invariants Suite that verifies the architectural truths of Runtime 1.0.

These are architectural certification tests, not feature tests. They answer:

> Is Runtime 1.0 still Runtime 1.0?

No witness algorithm, BundleTransport, RuntimeBootstrap, launcher, or scientific behavior changes.

---

## Files created

| Path | Role |
|------|------|
| `AstroApp/tests/runtime_invariants/harness.ts` | PASS/FAIL/SKIP runner helpers + report printer |
| `AstroApp/tests/runtime_invariants/paths.ts` | Bundle root resolution, temp copy, sanitize, HTTP fixture |
| `AstroApp/tests/runtime_invariants/contract_constants.ts` | Frozen contract mirror for TS assertions |
| `AstroApp/tests/runtime_invariants/identity.ts` | Bundle identity invariants |
| `AstroApp/tests/runtime_invariants/witness.ts` | Witness determinism / transport independence |
| `AstroApp/tests/runtime_invariants/transport.ts` | BundleTransport FS â†” URL equivalence |
| `AstroApp/tests/runtime_invariants/bootstrap.ts` | Single certification pipeline |
| `AstroApp/tests/runtime_invariants/launcher.ts` | Launcher â†” bootstrap parity |
| `AstroApp/tests/runtime_invariants/browser_boot.ts` | `PYODIDE_BROWSER_BOOT_OK` cold-boot |
| `AstroApp/tests/runtime_invariants/contract.ts` | Runtime Bundle Contract structure |
| `AstroApp/tests/runtime_invariants/pipeline.ts` | Canonical build order (static) |
| `AstroApp/tests/runtime_invariants/run_all.ts` | Suite entrypoint |
| `scripts/runtime_invariants.py` | Poetry/CLI wrapper |
| `.github/workflows/runtime-invariants.yml` | CI workflow (not part of `build_project`) |
| `docs/development/OBS_3G2_PHASE4_RUNTIME_INVARIANTS.md` | This report |

## Files modified

| Path | Change |
|------|--------|
| `AstroApp/package.json` | Added `runtime-invariants` script |

---

## Runtime invariants added

| Category | Count | Coverage |
|----------|------:|----------|
| Bundle Identity | 5 | Root resolve, manifest validate, witness deterministic, recorded==live, Pyodide index members |
| Witness Integrity | 4 | Sync==recorded, async FS==sync, URL==FS, rebind identical |
| BundleTransport | 2 | Deterministic selection, FSâ†”URL equivalence gate |
| Bootstrap Path | 5 | `selectBootstrapTransport`â†’`createBundleTransport`, bootstrap/certify pipeline source locks, live PASS, no alternate verifiers |
| Launcher Parity | 2 | PASS identity match; FAIL / `RuntimeDeterminismError` category match |
| Browser Boot | 1 | `loadPyodide({ indexURL })` â†’ `PYODIDE_BROWSER_BOOT_OK` |
| Runtime Contract | 7 | Contract SoT, required files/dirs, alias bytes, `core_files`, provenance, alias derivation |
| Build Pipeline | 4 | Canonical order, contract-before-bind, certify default-on, invariants not in build |

**Total:** 30 invariants

---

## Commands

```bash
# From AstroApp/
npm run runtime-invariants
# or
npx tsx tests/runtime_invariants/run_all.ts

# From repo root
poetry run python scripts/runtime_invariants.py
```

Optional skips:

- `ORAE_SKIP_BROWSER_BOOT=1` â€” skip Chromium/Edge cold-boot (reported as SKIP)

---

## CI integration

Workflow: `.github/workflows/runtime-invariants.yml`

- Triggers on `workflow_dispatch`, and on PRs/pushes that touch Runtime bootstrap, contract, bundle assets, or the invariants suite
- **Not** invoked from `scripts/build/build_project.py`
- Runs `poetry run python scripts/runtime_invariants.py`

---

## Test results (local, 2026-07-11)

```
==============================
Orae Runtime Invariants
==============================

Bundle Identity......... PASS
Witness Integrity....... PASS
BundleTransport......... PASS
Bootstrap Path.......... PASS
Launcher Parity......... PASS
Browser Boot............ PASS
Runtime Contract........ PASS
Build Pipeline.......... PASS

Runtime Invariants

PASS 30 / 30
```

---

## Deviations from Runtime 1.0 architecture

**None.** Phase 4 added tests and CI only.

**Observation (non-blocking):** staged `manifest.json` `core_files` currently lists index members + `pyodide.wasm`, while `pyodide_manifest_core_files()` also appends `wheels/pyodide-lock.json`. Phase 3 validator enforces index members only. The next assemble will sync the full list; Phase 5 may retire the wheels alias entirely. Invariants assert the Phase 3-enforced surface plus alias file byte identity.

---

## Remaining work

| Phase | Purpose |
|-------|---------|
| **OBS-3G2 Phase 5** | Compatibility Retirement â€” remove `pyodide.wasm`, extracted `stdlib/`, `wheels/pyodide-lock.json`, Node repair helpers |
| **OBS-3G2 Phase 6** | Runtime Architecture Lock â€” freeze docs + declare Runtime 1.0 frozen |
| **OBS-3G2 Phase 7** | Runtime Release Certificate â€” `runtime_release_certificate.json` + `.md` birth certificate |
| **OBS-3G2-D** | Documentation / UAEC retirement |

Scientific behavior remains byte-for-byte identical.
