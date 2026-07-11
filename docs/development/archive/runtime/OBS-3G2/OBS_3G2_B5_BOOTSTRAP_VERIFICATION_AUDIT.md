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
# OBS-3G2-B.5 â€” Runtime Bootstrap Verification Audit

**Phase:** OBS-3G2-B.5 (Investigation Only)  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Complete â€” no code changes  
**Date:** 2026-07-10  
**Evidence:** Terminal 8 (`BUILD_PROJECT_OK` + `Validation passed (embedded_dev layout)`), then packaged exe UI error

---

## Executive verdict

**Launcher Validation and RuntimeBootstrap are not the same check.**

| Path | What it validates | Runtime Bundle witness? |
|------|-------------------|-------------------------|
| `orae_aevara_launcher.py validate` | Python layout, static HTML pages, calendar artifact tree, registry | **No** â€” zero references to `runtime_bundle` / witnesses |
| Packaged Tauri exe | `bootstrapRuntime` â†’ `verifyRuntimeBundleIntegrity` | **Yes** â€” certified enforce |

The executable fails **before any digest comparison**, because desktop shell resolution yields a **URL / asset root**, and certified policy **rejects non-filesystem roots** for witness verification.

**Failure class:** shell-resolution / runtime-loader (not build-layer, not a bad staged bundle).

**Exact failing comparison:**

```text
bundleSupportsFilesystemVerification(bundle.bundle_root) === false
  AND getBundleVerificationMode() === "enforce"
â†’ throw "Runtime integrity verification failed."
```

There is **no** expected-digest vs computed-digest mismatch in this failure path. Digests are never computed.

---

## 1. Files inspected

| File | Role |
|------|------|
| `scripts/dev/orae_aevara_launcher.py` | `cmd_validate` / `validate_environment` |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | `bootstrapRuntime`, shell resolve, error wrap |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrapProvider.tsx` | UI surfaces bootstrap errors |
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | `verifyRuntimeBundleIntegrity`, filesystem gate |
| `AstroApp/src/runtime/bootstrap/ResolvedRuntimeBundle.ts` | desktop/web root resolution, manifest load |
| `AstroApp/src/runtime/bootstrap/RuntimeExecutionPolicy.ts` | certified â†’ enforce |
| `tauri/src-tauri/tauri.conf.json` | `frontendDist` embed source |

---

## 2. Launcher Validation call graph

```
cmd_validate()
  â””â”€ validate_environment(for_start=False)
       â”œâ”€ LAYOUT mode (embedded_dev in terminal log)
       â”œâ”€ _static_frontend_ready()          # index/observatory/calendar HTML
       â”œâ”€ LAYOUT.artifact_dir + panels      # CALENDAR models artifacts
       â”œâ”€ LAYOUT.registry_file
       â”œâ”€ LAYOUT.elp_sample
       â””â”€ optional Python import / calendar mode checks
  â””â”€ print "Validation passed (embedded_dev layout)."
```

**Source:** `scripts/dev/orae_aevara_launcher.py` L147â€“246, L586â€“595.

**Grep confirmation:** no matches for `runtime_bundle`, `witness`, `verifyRuntime`, or `bundle_manifest` in the launcher.

**Conclusion:** Launcher validate **cannot** attest Runtime Bundle integrity. It can pass while RuntimeBootstrap fails.

---

## 3. RuntimeBootstrap call graph (packaged desktop exe)

```
RuntimeBootstrapProvider.useEffect
  â””â”€ bootstrapAndInitializeRuntime()
       â””â”€ bootstrapRuntime()
            â”œâ”€ detectRuntimeShell()
            â”‚    â””â”€ Platform.OS === "web" + __TAURI__ / tauri.localhost
            â”‚         â†’ shell = "desktop"
            â”œâ”€ resolveShellRuntimeBundle({ shell: "desktop" })
            â”‚    â””â”€ resolveDesktopBundle()   # no repoRoot in browser
            â”‚         â”œâ”€ resolveDesktopBundleRoot()
            â”‚         â”‚    â†’ new URL("/assets/runtime_bundle/", location).href
            â”‚         â”‚      e.g. https://tauri.localhost/assets/runtime_bundle
            â”‚         â”‚      OR fallback "/assets/runtime_bundle"
            â”‚         â””â”€ loadResolvedRuntimeBundle({ bundleRoot: <URL>, shell: "desktop" })
            â”‚              â”œâ”€ fetch(manifest.json) via readTextAtBundleLocation  âœ“ can succeed
            â”‚              â””â”€ buildResolvedRuntimeBundle(...)                   âœ“ structural OK
            â”œâ”€ validateResolvedRuntimeBundle(bundle)                            âœ“ structure only
            â””â”€ verifyRuntimeBundleIntegrity(bundle)                             âœ— FAILS HERE
                 â”œâ”€ getBundleVerificationMode() â†’ "enforce"
                 â”‚    (policy "certified": !__DEV__ production export)
                 â”œâ”€ bundleSupportsFilesystemVerification(bundle_root) â†’ false
                 â”‚    (https?://â€¦ OR startsWith("/assets/"))
                 â””â”€ throw RuntimeDeterminismError(
                      "Runtime integrity verification failed."
                    )
                      // no verifyRuntimeBundle(), no digest walk
```

**UI mapping** (`RuntimeBootstrapProvider.tsx` L56â€“61):

- Title always: `"Runtime bootstrap failed."`
- Detail: error message `"Runtime integrity verification failed."`

Matches the reported executable symptoms.

---

## 4. First diverging execution point

| Step | Launcher validate | Packaged RuntimeBootstrap |
|------|-------------------|---------------------------|
| Entry | Python CLI | React Native Web in Tauri |
| Bundle resolve | **Never** | `resolveDesktopBundleRoot()` â†’ URL |
| Witness verify | **Never** | `verifyRuntimeBundleIntegrity` enforce |
| First divergence | â€” | Entry into Runtime TS bootstrap path |

They never share a verifier implementation.

---

## 5. What each path â€œseesâ€

### Launcher validate

| Item | Value |
|------|--------|
| Runtime Bundle root | **N/A â€” not inspected** |
| Manifest | N/A |
| Witness | N/A |
| Verifier | None |

### Packaged desktop RuntimeBootstrap

| Item | Value | Source |
|------|--------|--------|
| Shell | `desktop` | `detectRuntimeShell` L68â€“77 |
| Bundle root | URL under `/assets/runtime_bundle` | `resolveDesktopBundleRoot` L458â€“470 |
| Manifest path | `{bundleRoot}/manifest.json` (URL join) | `buildResolvedRuntimeBundle` L365 |
| Witness path | `{bundleRoot}/witnesses/bundle_manifest.sha256` | L366 |
| Manifest load | `fetch` of embedded frontend asset | `readTextAtBundleLocation` L315â€“330 |
| Policy | `certified` | `getRuntimeExecutionPolicy` L114â€“118 (`!__DEV__`) |
| Verification mode | `enforce` | `getBundleVerificationMode` L84â€“85 |
| Verifier impl | `RuntimeBundleVerifier.verifyRuntimeBundleIntegrity` | |
| Filesystem gate | **fails** | `isFilesystemBundleRoot` L79â€“86 |
| Expected digest | **not read** | |
| Computed digest | **not computed** | |
| First failing comparison | `bundleSupportsFilesystemVerification(root) === false` under enforce | L354â€“371 |

### Embedded vs staged desktop tree

| Location | Role for running exe |
|----------|----------------------|
| `dist/artifacts/frontend/assets/runtime_bundle/` | **Embedded** via `tauri.conf.json` `frontendDist` â†’ this is what `/assets/runtime_bundle` serves |
| `dist/artifacts/desktop/assets/runtime_bundle/` | Staged by G2-B for parity/tests; **not** Tauri `frontendDist` |

Confirmed present after build: frontend `manifest.json` + `witnesses/bundle_manifest.sha256` exist. Bundle content is available to fetch; verification still refuses URL roots.

---

## 6. Failure stage classification

| Stage | Occurs? |
|-------|---------|
| Before bundle resolution | No â€” shell detect + resolve run |
| Manifest load / structural validate | Can succeed (fetch + schema) |
| **Witness verification gate (filesystem support)** | **Yes â€” fails here** |
| Bundle tree digest compare | No â€” never reached |
| Calendar member hash | No |
| Cosmology zip hash | No |
| Pyodide provenance | No |
| After successful verification | No |

**Layer:** **shell-resolution / runtime-loader**  
(Not build-layer: G2-B produced a valid filesystem bundle. Not staging-layer for the embedded frontend copy. Not packaging omitting the bundle â€” frontend embed includes it. Not verifier digest math.)

---

## 7. Why this is consistent with G2-B success

G2-B made filesystem trees at:

- `dist/runtime_bundle/`
- shell mirrors including `dist/artifacts/frontend/assets/runtime_bundle/`

Node/CI tests pass `repoRoot` and get absolute filesystem paths â†’ `isFilesystemBundleRoot` true â†’ digests verify.

The packaged exe **never** passes `repoRoot`. It resolves a **browser/Tauri asset URL**. The OBS-3DF verifier is explicitly filesystem-only (`node:fs` walk in `verifyRuntimeBundle`). Under certified enforce, URL roots hard-fail with the generic integrity message.

---

## 8. Recommended minimal implementation phase (after this audit)

**Do not start G2-C yet.**

Insert a focused fix phase, e.g. **OBS-3G2-B.6 â€” Desktop/Web packaged witness verification**:

Minimal options (choose one in that phase; not decided here):

1. **Packaged-shell verification strategy** â€” allow certified web/desktop to verify without `node:fs` (fetch-based digest), or  
2. **Resolve filesystem-equivalent roots inside Tauri** (if the host can expose a real path to embedded assets), or  
3. **Documented certified policy exception** for URL roots that still proves member integrity another way  

Plus: optionally extend launcher validate to call the same Runtime Bundle checks the exe uses (so â€œValidation passedâ€ cannot contradict bootstrap).

G2-C (certify-runtime integration) remains valid **after** packaged bootstrap and filesystem CI agree.

---

## Scope confirmation

- No source modifications  
- No behavior changes  
- Scientific Runtime untouched  
