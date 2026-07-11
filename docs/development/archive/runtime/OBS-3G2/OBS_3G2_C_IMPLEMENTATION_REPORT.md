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
# OBS-3G2-C â€” Build Pipeline Runtime Certification Integration (Option A)

**Phase:** OBS-3G2-C  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2-B through OBS-3G2-B.6.6  
**Status:** Complete  
**Date:** 2026-07-10  
**Decision:** Option A â€” certification inside `build_project.py` after `release.lock`, before artifact validation

---

## Mission

Integrate Runtime Bundle certification into the canonical build pipeline so every production build certifies the Runtime Bundle before artifact validation, without changing Runtime science, BundleTransport semantics, bootstrap behavior, or Runtime identity.

---

## Files created

| Path | Role |
|------|------|
| `AstroApp/scripts/certify_runtime_build.ts` | Build certification entry: `certifyRuntimeBundleRoot()` for all present roots; writes `dist/runtime_certification/runtime_certification.json` atomically |
| `AstroApp/scripts/certify_runtime.py` | Thin Python wrapper invoked by `build_project.py` (distinct from repo-root `scripts/certify_runtime.py` OBS-3F suite gate) |
| `docs/development/OBS_3G2_C_IMPLEMENTATION_REPORT.md` | This report |

---

## Files modified

| Path | Change |
|------|--------|
| `scripts/build/build_project.py` | After `assemble_release_lock(...)`: shell freshness â†’ Runtime Certification â†’ then artifact validation; `ORAE_SKIP_CERTIFY=1` bypass |
| `AstroApp/src/runtime/bootstrap/BundleTransport.ts` | `compareBundleRelativePaths()` â€” casefold-equivalent relative-path order (replaces `localeCompare`); used by FS walk + URL inventory |
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | Sync witness digest uses the same relative-path comparator as async/`listFiles` |
| `buildlib/runtime_bundle.py` | `bind_witnesses()` sorts by `relative.as_posix().casefold()` (explicit portable key; **Windows digest unchanged**) |

---

## Build pipeline insertion point

**File:** `scripts/build/build_project.py`  
**Location:** immediately after `assemble_release_lock(...)` / `assert_release_lock(...)`, before artifact validation.

### Before

```
â€¦ â†’ frontend â†’ desktop â†’ release.lock â†’ artifact validation â†’ BUILD_PROJECT_OK
```

### After

```
â€¦ â†’ frontend â†’ desktop â†’ release.lock
  â†’ shell freshness (assert / restage)
  â†’ Runtime Certification (AstroApp/scripts/certify_runtime.py)
  â†’ artifact validation
  â†’ BUILD_PROJECT_OK
```

---

## Certification output

**Directory:** `dist/runtime_certification/` (current build only; prior entries deleted before write)  
**Artifact:** `dist/runtime_certification/runtime_certification.json`

Fields include:

- `bundle_id` â€” Runtime Bundle ID  
- `witness_digest` â€” `bundle_manifest.sha256`  
- `transport` â€” FILESYSTEM / URL / MIXED  
- `policy` â€” `certified`  
- `status` â€” PASS / FAIL  
- `timestamp` â€” ISO-8601  
- `runtime_version` â€” from `manifest.json`  
- per-root results (canonical / expo / web / desktop when present)

Atomic write: clear directory â†’ write `.tmp` â†’ rename.

Certification does **not** mutate Runtime Bundle bytes.

---

## `ORAE_SKIP_CERTIFY` behavior

| Env | Behavior |
|-----|----------|
| unset / other | Certify (default) |
| `ORAE_SKIP_CERTIFY=1` (also `true`/`yes`) | Skip certification; print `Runtime certification skipped (ORAE_SKIP_CERTIFY=1)`; continue build |

Local iteration only. Production builds must certify.

---

## Failure behavior

Certification FAIL â†’ `_run(...)` non-zero â†’ build aborts before artifact validation, desktop/frontend packaging already done in this pipeline order, but **no** artifact validation / `BUILD_PROJECT_OK` on a failed Runtime.

A failed Runtime must not be treated as a successful release build.

---

## Shell freshness

Before certification:

1. `assert_shell_bundle_parity()`  
2. On failure â†’ `stage_all_shell_bundles()` â†’ re-assert  

Ensures staged shell copies match the canonical Runtime Bundle before certify.

---

## Launcher parity

`poetry run python scripts/orae_aevara_launcher.py validate` (and `scripts/dev/...`) uses the same `certifyRuntimeBundleRoot()` path as build certification and RuntimeBootstrap.

Validated after this phase: **PASS** on canonical, expo, web, and desktop roots (identical `bundle_id` + `witness_digest`).

---

## Prerequisite fix â€” witness member order parity

G2-C surfaced a pre-existing binder/verifier order mismatch:

| Layer | Previous behavior | Effect |
|-------|-------------------|--------|
| Python `bind_witnesses` | `sorted(Path)` â€” **case-insensitive on Windows** | Witness `d9d5a135â€¦` |
| TS verifier | `localeCompare` (ICU) then case-sensitive ASCII | Identity mismatch on Windows |

**Fix (verification parity only; hash format unchanged):**

- TS: sort relative POSIX paths with casefold-equivalent order (`toLowerCase` primary, code-unit tie-break) via `compareBundleRelativePaths`
- Python: explicit `key=â€¦as_posix().casefold()` (same Windows digest as before; portable vs Linux `Path` sort)

Concatenation format (`rel + \\0 + content + \\0`) and SHA-256 unchanged. Scientific outputs unchanged. Witness digest on this tree **unchanged** (`d9d5a135â€¦`).

---

## Deviations from Runtime 1.0 / G2-C contract

| Item | Notes |
|------|--------|
| Witness hash algorithm | **None** â€” same concatenation + SHA-256 |
| BundleTransport API | **None** â€” sort helper only |
| RuntimeBootstrap / launcher verifier | **None** â€” still `certifyRuntimeBundleRoot` â†’ same integrity path |
| Scientific computation | **None** |
| Portable sort key in `bind_witnesses` | Explicit `casefold(rel)` â€” **Windows digest identical**; clarifies cross-platform binder order |
| Verifier path sort | Replaced `localeCompare` with binder-matching order (required for certification PASS) |

Expected science / identity deviations: **none**.

---

## Validation performed

| Step | Result |
|------|--------|
| `python AstroApp/scripts/certify_runtime.py` | **Runtime Certification PASS** (4 roots) |
| `dist/runtime_certification/runtime_certification.json` | Written; status PASS |
| `tsx tests/test_runtime_bundle_verification.ts` | 13/13 PASS |
| `tsx tests/test_launcher_runtime_validation_parity.ts` | 2/2 PASS |
| `python scripts/orae_aevara_launcher.py validate` | **Validation passed** |

Full `preflight_release_build.py` + end-to-end `build_project.py` (WASM/Tauri) not re-run in this session; insertion point and certify step are wired and proven in isolation.

---

## Remaining work before OBS-3G2-D

1. Optional: one full `poetry run python scripts/preflight_release_build.py` â†’ `build_project.py` release cycle to confirm packaging + boot with the new gate.  
2. OBS-3G2-D â€” docs / UAEC retirement (out of scope for G2-C).  
3. Optional follow-up: add a focused unit test that `compareBundleRelativePaths` matches Python `casefold(rel)` on mixed-case stdlib names (`cProfile` vs `calendar`).

---

## Contract checklist (G2-C.1â€“G2-C.8)

| ID | Requirement | Status |
|----|-------------|--------|
| G2-C.1 | Insert after `assemble_release_lock`, before artifact validation | Done |
| G2-C.2 | Invoke via `certifyRuntimeBundleRoot()` (no duplicate verifier) | Done |
| G2-C.3 | `dist/runtime_certification/` current-only, atomic overwrite | Done |
| G2-C.4 | JSON fields (id, witness, transport, policy, PASS/FAIL, timestamp, version) | Done |
| G2-C.5 | FAIL aborts build before artifact validation | Done |
| G2-C.6 | `ORAE_SKIP_CERTIFY=1` | Done |
| G2-C.7 | Shell freshness before certify | Done |
| G2-C.8 | No timestamped history / accumulation | Done |
