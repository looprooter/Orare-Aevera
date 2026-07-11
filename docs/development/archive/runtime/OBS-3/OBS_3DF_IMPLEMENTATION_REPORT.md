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
# OBS-3DF â€” Runtime Bundle Witness Verification & Integrity Certification

**Phase:** OBS-3DF  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

Add runtime verification that the resolved runtime bundle matches its build-time witnesses **before** Certified Runtime execution begins.

## Architectural chain (updated)

```
Build
  â†“
Distribution
  â†“
Bundle + Witnesses
  â†“
Shell Bootstrap
  â†“
ResolvedRuntimeBundle
  â†“
Verify Integrity          â† OBS-3DF
  â†“
Runtime Initialization
  â†“
Backend
  â†“
Substrate
```

Certified execution requires:

```
ResolvedRuntimeBundle + Valid Witness Chain
```

## Integrity architecture

Witness verification belongs **between** shell bootstrap and runtime initialization â€” not inside RuntimeKernel, backends, substrates, WASM, or Pyodide.

The runtime never asks *"Am I trustworthy?"* The bootstrap layer answers that before execution.

## Witness chain

| Witness | Scope |
|---------|--------|
| `witnesses/bundle_manifest.sha256` | `manifest.json` + all bundle members (sorted relative paths); excludes `witnesses/bundle_manifest.sha256` when verifying (file is written after digest at bind time) |
| `manifest.json` â†’ `engines.calendar.file_shas` | Calendar WASM artifacts |
| `manifest.json` â†’ `engines.cosmology.scientific_package.sha256` | `cosmology_bundle.zip` |
| `engines/cosmology/pyodide/pyodide_runtime_provenance.json` | `pyodide.js`, `pyodide.wasm`, `stdlib/*`, `wheels/*` |

Additional witness files (`uaec_manifest.json`, `.orae-cosmology-bundle-provenance.json`, `release.lock.json`) are included in the bundle tree witness digest but are not separately re-validated in OBS-3DF (OBS-3E offline certification extends this).

## Verification ownership

| Layer | Responsibility |
|-------|----------------|
| `RuntimeBundleVerifier.ts` | Read manifest, resolve witness paths, hash members, compare witnesses |
| `RuntimeBootstrap.ts` | Call `verifyRuntimeBundleIntegrity()` after `validateResolvedRuntimeBundle()` |
| `RuntimeExecutionPolicy.ts` | Certified enforce / Development warn / Testing configurable |

Verification APIs are **not** exported through `public.ts`, `RuntimeContractClient`, or executeQuery envelopes.

## Bootstrap flow

**Before (OBS-3DE):**

```
resolveBundle() â†’ initializeRuntime()
```

**After (OBS-3DF):**

```
resolveBundle() â†’ verifyBundleIntegrity() â†’ initializeRuntime()
```

## Failure semantics

Certified failures emit semantic messages only â€” never raw SHA256 mismatches or filesystem paths:

| Condition | Message |
|-----------|---------|
| General failure | `Runtime integrity verification failed.` |
| Missing witness | `Runtime bundle witness missing.` |
| Member hash drift | `Runtime bundle integrity failure.` |
| Tree witness mismatch | `Bundle identity mismatch.` |
| Pyodide drift | `Pyodide runtime provenance mismatch.` |

## Certified vs development behavior

| Policy | Verification |
|--------|--------------|
| **Certified** | Required â€” missing witness or hash mismatch throws |
| **Development** | Optional â€” failures warn via `console.warn`, bootstrap continues |
| **Testing** | Default enforce; override with `ORAE_RUNTIME_BUNDLE_VERIFY=skip\|warn\|enforce` |

## Files added / modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | **New** â€” witness verification |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | Integrate verification before init |
| `AstroApp/src/runtime/bootstrap/RuntimeExecutionPolicy.ts` | Verification mode + semantic constants |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export verifier (infrastructure only) |
| `AstroApp/tests/test_runtime_bundle_verification.ts` | **New** test suite |

## Tests

Run from `AstroApp/`:

```bash
npx tsx tests/test_runtime_bundle_verification.ts
```

Coverage:

- Valid bundle â€” verification passes, witness digest matches Python `bind_witnesses()`
- Certified bootstrap â€” verification passes, runtime starts
- Missing witness â€” semantic failure
- Modified manifest â€” bundle identity mismatch
- Modified WASM â€” calendar integrity failure
- Modified cosmology zip â€” cosmology integrity failure
- Modified Pyodide file â€” pyodide provenance failure
- Development warn mode â€” bypass with warning
- Testing skip mode â€” configurable bypass

Regression suites (must continue passing):

```bash
npx tsx tests/test_shell_runtime_bootstrap.ts
npx tsx tests/test_runtime_execution_policy.ts
npx tsx tests/test_calendar_runtime_bundle_injection.ts
npx tsx tests/test_cosmology_runtime_bundle_injection.ts
npx tsx tests/test_runtime_abi_semantics.ts
```

## Explicit non-goals (unchanged)

- No encryption, signatures, or keys
- No bundle format changes
- No runtime ABI changes
- No scientific engine / WASM / Pyodide modifications
- Offline certification deferred to OBS-3E

## Platform note

Filesystem witness verification runs when `bundle_root` resolves to a local path (Node CI, repo-root bootstrap). Virtual Metro asset roots (`@/assets/runtime_bundle`) require asset-byte verification in a follow-up; build-time `verify_completeness()` remains the staging gate until OBS-3E.

After bundle content changes, rebind witnesses via `RuntimeBundleBuilder.bind_witnesses()` (or `assemble_runtime_bundle`) so `witnesses/bundle_manifest.sha256` matches the current tree. OBS-3DF tests self-heal a stale witness on the staged Expo bundle when needed.

## Guiding principle

OBS-3C created the runtime. OBS-3DE connected the runtime. **OBS-3DF proves the runtime.**

A Certified Runtime does not merely execute artifacts. It executes verified artifacts.

OBS-3E can now begin offline certification as the final phase.
