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
# OBS-1A â€” Observatory Bootstrap & Runtime Integration Audit

**Mode:** Investigation only Â· No code changes Â· No fixes Â· Documentation only  
**Date:** 2026-07-09  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Evidence sources:** Source inspection, build log `terminals/1.txt` (2026-07-08 release build), certification docs

---

## Executive Summary

Observatory does **not** talk to Pyodide directly. It calls `getCosmologyLive()` through the Application SDK, which routes through **certified Runtime 1.0** to the **cosmology backend**, which delegates to `wasm/pyodide_bridge`.

The chain is architecturally correct at the Runtime layer. Failures occur **below** the Runtime ABI, in the Pyodide bootstrap and asset pipeline â€” and in Metro's ability to bundle the canonical `runtime.ts` for static export.

**Five audit questions â€” answered with evidence:**

| # | Question | Answer |
|---|----------|--------|
| 1 | Why is jsDelivr used instead of local assets? | `PYODIDE_INDEX_URL` defaults to jsDelivr CDN in `wasm/pyodide_bridge/types.ts`. No local `pyodide.js` is staged into `AstroApp/assets`. Browser bootstrap (`runtime.web.ts`) injects a `<script src="{indexURL}pyodide.js">`. |
| 2 | Why does Expo reject the loader? | Static export fails at Metro transform of `wasm/pyodide_bridge/runtime.ts:23` â€” dynamic `import(pathToFileURL(...))` is invalid for static rendering. Build never completes; cosmology bundle never reaches export tree. |
| 3 | Does Observatory bypass Runtime? | **No.** UI â†’ `facade` â†’ `RuntimeContractClient` â†’ `RuntimeKernel.executeQuery()` â†’ cosmology backend â†’ pyodide_bridge. |
| 4 | How is COSMOLOGY intended to enter Python? | Build `cosmology_bundle.zip` â†’ mount into Pyodide VFS at `/cosmology_repo` â†’ `sys.path` â†’ `CosmologyAPI` wrappers â†’ `cosmology_*` Python functions. |
| 5 | What is the first failing link? | **Build:** Metro static export at `runtime.ts:23`. **Runtime (browser):** Pyodide script load from jsDelivr (`runtime.web.ts:28`) before Python or COSMOLOGY mount. |

**Subsystem owning the failure:** Pyodide bootstrap layer (`pyodide_bridge` + `pyodide_web` shims + Metro resolver), not Observatory UI and not Runtime kernel semantics.

---

# Section 1 â€” UI Bootstrap

## 1.1 Observatory Screen Entry

| Item | Evidence |
|------|----------|
| Route | `src/app/index.tsx` redirects to `/observatory` |
| Screen module | `src/app/observatory.tsx` â†’ `src/screens/ObservatoryScreen.tsx` |
| Primary data call | `getCosmologyLive()` from `@/engine/facade` (line 28, 47) |
| Metadata call | `fetchFieldMetadataRegistry()` from `@/lib/cosmicApi` â†’ `apiGet("cosmology.metadata.fields")` |

**No Observatory-specific Pyodide imports exist in the UI layer.** The screen is a pure consumer of contract-shaped JSON.

## 1.2 Initialization Sequence

```
ObservatoryScreen mount
  â”œâ”€ useEffect [] â†’ fetchFieldMetadataRegistry() (parallel, non-blocking)
  â””â”€ useEffect [load] â†’ load(false)
        â”œâ”€ setLoading(true), setError(null)
        â”œâ”€ await getCosmologyLive()
        â”œâ”€ guardEnginePresentation(data.view_model.observatory)
        â”œâ”€ setPlatforms(observatory) on success
        â””â”€ setError(message) on catch
  â””â”€ setInterval 5000ms â†’ load(true) refresh
```

**Hooks:** `useState`, `useCallback`, `useEffect` only. No custom Observatory bootstrap hook. No provider gates Observatory specifically.

## 1.3 Availability State

| State variable | Meaning |
|----------------|---------|
| `loading` | `true` during initial fetch |
| `platforms` | Non-null when `cosmology.live` returned valid observatory view model |
| `error` | Non-null when fetch threw or presentation guard failed |

**"Available"** = `platforms !== null` and no blocking `error`.  
**"Unavailable"** = `error !== null` â€” renders error box regardless of partial metadata load.

## 1.4 Where "Observatory unavailable" Originates

**File:** `AstroApp/src/screens/ObservatoryScreen.tsx` lines 101â€“108

```tsx
{error ? (
  <View style={styles.errorBox}>
    <Text style={styles.errorTitle}>Observatory unavailable</Text>
    <Text style={styles.errorText}>{renderEmptyState(error)}</Text>
```

The title string is **hardcoded in the screen**. The body is the caught exception message passed through `renderEmptyState()` (`src/lib/renderEmptyState.ts`).

**Typical error message chain (observed):**

```
getCosmologyLive()
  â†’ RuntimeContractClient.query("cosmology.live")
  â†’ envelope status "error" OR thrown Error
  â†’ e.message = "Failed to load Pyodide from https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js"
  â†’ Observatory unavailable (title) + message (body)
```

The jsDelivr error string is produced in `AstroApp/src/engine/pyodide_web/runtime.web.ts` line 28 (`script.onerror`).

## 1.5 UI Layer Findings

| Finding | Status |
|---------|--------|
| Observatory owns presentation only | âœ“ Confirmed |
| No direct Pyodide/backend imports in screen | âœ“ Confirmed |
| Error surface is generic catch-all | âœ“ Confirmed â€” does not distinguish Pyodide vs contract vs network |
| Retry re-enters same chain | âœ“ Confirmed â€” `load(false)` calls `getCosmologyLive()` again |

---

# Section 2 â€” Execution Chain

## 2.1 Documented Chain (Observatory â†’ Python)

```
ObservatoryScreen
  getCosmologyLive()
    facade.executeQuery("cosmology.live")          [Application SDK]
      RuntimeContractClient.query()               [envelope parse/validate/offline guards]
        RuntimeKernel.executeQuery()              [Runtime Tier 1 â€” CERTIFIED]
          Dispatcher.resolveBackendForOperation() [route: cosmology]
          cosmologyBackend.initialize()           [lazy â€” first cosmology execute]
            getPyodideRuntime()                   [pyodide_bridge/runtime OR pyodide_web shim]
          cosmologyBackend.execute()
            queryCosmologyEnvelope()              [pyodide_bridge/cosmology_runner]
              getPyodideRuntime()
              callPython("cosmology_live", ...)
                pyodide.runPythonAsync(...)
                  CosmologyAPI.live()             [Python â€” mounted COSMOLOGY]
```

## 2.2 Stage Classification

| Stage | Status | Evidence |
|-------|--------|----------|
| Screen mounts | **Confirmed** | `ObservatoryScreen.tsx` |
| `getCosmologyLive()` invoked | **Confirmed** | `facade.ts:40-41` |
| RuntimeContractClient | **Confirmed** | `facade.ts:29`, `runtimeContractClient.ts:47` |
| RuntimeKernel.executeQuery | **Confirmed** | `RuntimeKernelCore.ts:67-85` |
| Dispatcher routes `cosmology.live` â†’ cosmology | **Confirmed** | `routes.ts:14-15,33-34` |
| cosmologyBackend adapter | **Confirmed** | `cosmologyBackend.ts` |
| pyodide_bridge runtime | **Confirmed** | `runtime.ts` / `runtime.web.ts` (platform-dependent) |
| Pyodide `loadPyodide` | **Confirmed** â€” fails at runtime | jsDelivr script error |
| COSMOLOGY zip mount | **Inferred** â€” blocked | Never reached if Pyodide fails |
| Python `CosmologyAPI` | **Unknown** at runtime | Blocked upstream |
| Query return to UI | **Unknown** at runtime | Blocked upstream |

## 2.3 Runtime Relationship

**Observatory does NOT bypass Runtime.**

| Integration point | Module | Role |
|-------------------|--------|------|
| Application entry | `facade.getCosmologyLive()` | Typed shortcut |
| Contract shell | `RuntimeContractClient` | Envelope + offline guards |
| Execution authority | `RuntimeKernel.executeQuery()` | Sole execute path |
| Backend identity | `cosmologyBackend` via `BackendRegistry` | Pyodide lifecycle owner |
| Substrate | `wasm/pyodide_bridge/*` | Below Runtime Tier 2 |

Runtime **does not** load Pyodide directly. The cosmology **backend adapter** calls `getPyodideRuntime()` during `initialize()` and execution delegates to `cosmology_runner`.

## 2.4 Dual-Module Risk (Metro Web)

**Evidence:** `metro.config.js` applies web shims only to relative imports **from within** `pyodide_bridge/`:

```javascript
// PYODIDE_WEB_SHIMS redirect ./runtime â†’ runtime.web.ts (platform === "web" only)
```

But `cosmologyBackend.ts` imports runtime via monorepo path:

```typescript
import { getPyodideRuntime } from "../../../../../wasm/pyodide_bridge/runtime";
```

This resolves through `resolveMonorepoWasmImport` â†’ **canonical `runtime.ts`** â€” **not** the web shim.

Meanwhile `cosmology_runner.ts` imports `./runtime` â†’ **may** resolve to `runtime.web.ts` on web.

**Result:** Two separate Pyodide singleton modules may exist in the web bundle (`pyodidePromise` in both files). Status: **inferred architectural hazard** â€” requires OBS-1B verification, not fixed here.

## 2.5 Dev Mode Divergence

When `EXPO_PUBLIC_RUNTIME_MODE=dev`, `facade` routes to `devTransport` HTTP â€” **not** Pyodide. Observatory in dev mode would hit FastAPI `/cosmology/live`, not the Pyodide chain. Production/release/wasm modes use the chain above.

---

# Section 3 â€” Asset Topology

## 3.1 Master Asset Table

| Asset | Producer | Canonical location | Expo `assets/` mirror | Export mirror | Consumer | Load mechanism |
|-------|----------|-------------------|----------------------|---------------|----------|----------------|
| `engine.wasm` | `build_wasm_engine.py` â†’ stage | `dist/artifacts/wasm/engine.wasm` | `AstroApp/assets/wasm/engine.wasm` | `frontend/assets/wasm/` (post-export) | Calendar backend | WASM instantiate via `wasmEngineCore` |
| `wasmManifest.json` | WASM build | `AstroApp/assets/wasmManifest.json` | âœ“ (in assets root) | post-export copy | Artifact resolution | `resolveEngineArtifacts` |
| `aevara_state.json` | temporal lock | `AstroApp/assets/` | âœ“ | UAEC unified | Provenance | static read |
| `artifact_pack.json` | calendar pack | `wasm/calendar/` â†’ UAEC | `AstroApp/assets/` | UAEC unified | Calendar replay | bundled |
| `cosmology_bundle.zip` | `build_cosmology_bundle()` | `dist/artifacts/pyodide/cosmology_bundle.zip` | **NOT mirrored** | `frontend/artifacts/pyodide/` (post-export only) | `loader.ts` / `loader.web.ts` | `fetch()` + unzip |
| `pyodide.js` | npm `pyodide` package / CDN | `node_modules/pyodide/` | **Not staged** | **Not staged** | `runtime.web.ts` script tag | CDN default |
| `pyodide.mjs` | npm `pyodide` package | `node_modules/pyodide/pyodide.mjs` | **Not staged** | N/A (blocked at export) | `runtime.ts` Node fallback | dynamic import â€” **fails static export** |
| `python_stdlib` etc. | Pyodide release | CDN `full/` directory | **Not staged** | **Not staged** | `loadPyodide({ indexURL })` | CDN via `PYODIDE_INDEX_URL` |
| UAEC unified | `assemble_unified_bundle()` | `dist/artifacts/unified/` | partial mirror | via `mirror_unified_to_frontend_assets` | distribution | copy |

## 3.2 Why jsDelivr Is Used

**File:** `wasm/pyodide_bridge/types.ts` lines 17â€“19

```typescript
export const PYODIDE_INDEX_URL =
  process.env.EXPO_PUBLIC_PYODIDE_INDEX_URL ??
  "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
```

**Evidence:**

1. Default is explicit jsDelivr URL matching observed error message.
2. `EXPO_PUBLIC_PYODIDE_INDEX_URL` is not set in standard release build (`build_static_frontend.py` sets only `EXPO_PUBLIC_RUNTIME_MODE=release`).
3. `mirror_unified_to_expo()` (`buildlib/uaec.py:112-120`) copies wasm + manifests â€” **does not copy Pyodide runtime files or cosmology bundle to `AstroApp/assets`**.
4. Local `node_modules/pyodide` exists for Node/tests but is **not wired as browser `indexURL`** in production path.
5. `runtime.web.ts` loads `{indexURL}pyodide.js` via `<script>` tag â€” inherently CDN-oriented unless env overrides index URL to a bundled path.

**Local loading:** Partially implemented for Node (`runtime.ts` uses `packageDir: node_modules/pyodide`). **Not implemented for browser offline release.**

## 3.3 cosmology_bundle.zip Pipeline

```
COSMOLOGY/**/*.py (repo)
  â†“ build_cosmology_bundle() [buildlib/pyodide_bundle.py]
dist/artifacts/pyodide/cosmology_bundle.zip
  â†“ assemble_unified_bundle()
dist/artifacts/unified/cosmology_bundle.zip
  â†“ mirror_unified_to_expo()     â†’ NOT copied to AstroApp/assets
  â†“ mirror_cosmology_bundle_to_export() â†’ ONLY after successful Expo export
dist/artifacts/frontend/artifacts/pyodide/cosmology_bundle.zip
```

**Build log evidence (terminal):** Expo export fails **before** `mirror_unified_to_frontend_assets` runs â€” cosmology bundle never reaches frontend export in failing builds.

**Runtime default fetch URL:** `/artifacts/pyodide/cosmology_bundle.zip` (`loader.web.ts:84-87`) â€” only valid after successful static export + mirror.

## 3.4 Offline Guard Interaction

`RuntimeContractClient` calls `installOfflineFetchGuard()` before execute (`runtimeContractClient.ts:40`).

`offlineGuardCore.ts` blocks `fetch()` to external origins in wasm/release mode. **Script tag loading of jsDelivr is not intercepted by fetch guard**, but Pyodide's subsequent WASM/stdlib fetches may be blocked if they use `fetch()` to CDN.

**Implication:** Even if `pyodide.js` script loads, offline guard may block Pyodide's internal asset fetches from CDN. Local Pyodide staging would be required for true offline cosmology.

---

# Section 4 â€” Loader Layer (Pyodide Bootstrap)

## 4.1 Module Map

| Module | Role | Platform |
|--------|------|----------|
| `wasm/pyodide_bridge/runtime.ts` | Canonical bootstrap â€” npm `import("pyodide")` + Node `pathToFileURL` fallback | Node + bundled web (problematic) |
| `wasm/pyodide_bridge/loader.ts` | Mount COSMOLOGY â€” Node repo walk, zip fetch, or zip bytes | Node + browser |
| `wasm/pyodide_bridge/cosmology_runner.ts` | Python invocation + envelope formatting | All |
| `AstroApp/src/engine/pyodide_web/runtime.web.ts` | Browser script-tag bootstrap | Web (shim target) |
| `AstroApp/src/engine/pyodide_web/loader.web.ts` | Browser zip mount (fflate sync) | Web (shim target) |
| `AstroApp/metro.config.js` | Junction + web shim resolver | Build time |

## 4.2 Loader Selection Logic

**Canonical `runtime.ts` `loadPyodideModule()`:**

1. Try `import("pyodide")` from npm
2. On failure (Node): `import(pathToFileURL(...pyodide.mjs))` â€” **line 23, fails Metro static export**
3. `initPyodide()`: if Node â†’ `packageDir: node_modules/pyodide`; else â†’ `loadPyodide({ indexURL: PYODIDE_INDEX_URL })`

**Web shim `runtime.web.ts`:**

1. If `window.loadPyodide` exists â†’ use it
2. Else inject `<script src="{PYODIDE_INDEX_URL}pyodide.js">`
3. Call `window.loadPyodide({ indexURL })`

## 4.3 Build Failure Evidence

From `terminals/1.txt` lines 108â€“115:

```
Static rendering is enabled.
| Dynamic import at line 23: import(pathToFileURL(path.join(pkgRoot, "pyodide.mjs")).href)
SyntaxError: pyodide_bridge\runtime.ts:Invalid call at line 23: import(pathToFileURL(...))
```

**Interpretation:** Expo static export analyzes/bundles `runtime.ts` including the Node-only dynamic import. Metro cannot evaluate `pathToFileURL` at build time. Export exits code 1 **before** WASM staging or cosmology mirror completes.

**Does Runtime influence this?** Indirectly â€” `cosmologyBackend.ts` (Runtime Tier 2) imports canonical `runtime.ts`, pulling it into the production bundle graph regardless of web shims.

**Does Expo influence this?** Directly â€” static rendering + Metro transform worker rejects non-literal dynamic import.

## 4.4 Runtime vs Loader Ownership

| Concern | Owner (certified) |
|---------|-------------------|
| When to init Pyodide | `cosmologyBackend.initialize()` via Runtime lazy execute |
| How to init Pyodide | `pyodide_bridge` (substrate) â€” **not Runtime ABI** |
| Where Pyodide loads from | `types.PYODIDE_INDEX_URL` + Metro shims â€” **not Runtime** |
| COSMOLOGY mount | `loader.ts` / `loader.web.ts` |

---

# Section 5 â€” COSMOLOGY Integration (Intended Path)

## 5.1 Bundle â†’ Python

```
1. BUILD: build_cosmology_bundle()
   - Zip curated COSMOLOGY/*.py (excludes observatory/, validation/, etc.)
   - Output: dist/artifacts/pyodide/cosmology_bundle.zip

2. MOUNT: mountCosmologySource(pyodide)
   - fetch zip from EXPO_PUBLIC_PYODIDE_COSMOLOGY_BUNDLE_URL
     OR default /artifacts/pyodide/cosmology_bundle.zip
   - unzip â†’ Pyodide FS at /cosmology_repo/COSMOLOGY/...

3. WIRE: pyodide.runPythonAsync(...)
   - sys.path.insert(0, "/cosmology_repo")
   - from COSMOLOGY.public.api import CosmologyAPI
   - Define cosmology_compute, cosmology_live, cosmology_field_metadata

4. EXECUTE: cosmology_runner.callPython()
   - cosmology_live â†’ CosmologyAPI.live(t, include_direct, include_derived)

5. ENVELOPE: queryCosmologyEnvelope()
   - JSON contract envelope â†’ cosmologyBackend.execute() â†’ kernel â†’ contract client â†’ UI
```

## 5.2 Observatory Data Shape

`cosmology.live` returns `CosmologyLiveResponse` with `view_model.observatory` containing `developer`, `astronomy`, `astrology` platform sections (`types/cosmologyLive.ts`).

Observatory screen reads **only** `data.view_model.observatory` â€” it does not call COSMOLOGY Python APIs directly.

## 5.3 Node Test Path (Working Reference)

`AstroApp/tests/test_pyodide_cosmology.ts` imports directly from `wasm/pyodide_bridge` and runs in Node with repo-root COSMOLOGY walk â€” **bypasses Metro, Expo, and CDN**. This path can pass while Observatory browser path fails.

---

# Section 6 â€” Failure Map (Heat Map)

## 6.1 Build-Time Chain (Release â€” terminal evidence)

| Stage | Status | Evidence |
|-------|--------|----------|
| Preflight | âœ“ | `PREFLIGHT_RELEASE_BUILD_OK` |
| WASM build + stage | âœ“ | `WASM_BUILD_OK`, `MOBILE_WASM_STAGE_OK` |
| cosmology_bundle.zip build | âœ“ | `Wrote dist\artifacts\pyodide\cosmology_bundle.zip` |
| UAEC assemble + Expo mirror | âœ“ | `UAEC mirrored -> AstroApp\assets` |
| Expo static export start | âœ“ | Metro bundler starts |
| Metro analyzes pyodide_bridge/runtime.ts | âœ— | Dynamic import warning â†’ SyntaxError line 23 |
| Expo export complete | â€” | blocked |
| WASM staged in export | â€” | `EARLY EXIT` before `_stage_wasm_in_export` |
| cosmology_bundle mirrored to frontend | â€” | blocked |
| Tauri validation | â€” | blocked (`ModuleNotFoundError: runtime_layout` â€” separate launcher issue) |

**First failing link (build):** Metro static transform of `wasm/pyodide_bridge/runtime.ts:23`

## 6.2 Runtime Chain (Browser / Observatory UI)

| Stage | Status | Evidence |
|-------|--------|----------|
| Screen mounts | âœ“ | ObservatoryScreen renders |
| `getCosmologyLive()` called | âœ“ | useEffect on mount |
| RuntimeContractClient.query | âœ“ | facade â†’ contract client |
| Offline guard installed | âœ“ | before kernel execute |
| RuntimeKernel.executeQuery | âœ“ | routes to cosmology |
| cosmologyBackend.initialize | ? | calls canonical `getPyodideRuntime` |
| Pyodide loader selected | âœ“ | web shim uses jsDelivr (error message match) |
| `pyodide.js` loaded | âœ— | `Failed to load Pyodide from https://cdn.jsdelivr.net/...` |
| Python runtime created | â€” | blocked |
| cosmology_bundle fetched/mounted | â€” | blocked |
| COSMOLOGY imported | â€” | blocked |
| `cosmology.live` executed | â€” | blocked |
| Observatory view model rendered | â€” | blocked |

**First failing link (runtime):** Pyodide script load from jsDelivr CDN (`runtime.web.ts:25-28`)

## 6.3 Error Message Provenance

| User-visible text | Origin |
|-------------------|--------|
| `Observatory unavailable` | `ObservatoryScreen.tsx:103` (static title) |
| `Failed to load Pyodide from https://cdn.jsdelivr.net/...` | `runtime.web.ts:28` â†’ caught â†’ `setError` |
| `Engine state unavailable` | `renderEmptyState()` if UNRESOLVED contract; or `guardEnginePresentation` throw |

---

# Section 7 â€” Architectural Findings

## 7.1 Current Ownership

| Concern | Current owner | Tier |
|---------|---------------|------|
| Observatory presentation | `ObservatoryScreen` + platform components | Application (UI) |
| Contract execution routing | `RuntimeKernel` + Dispatcher | Runtime Tier 1â€“2 |
| Cosmology backend lifecycle | `cosmologyBackend` adapter | Runtime Tier 2 |
| Pyodide singleton | `pyodide_bridge/runtime.ts` (+ web shim duplicate) | Substrate Tier 3 |
| COSMOLOGY VFS mount | `pyodide_bridge/loader.ts` | Substrate Tier 3 |
| Python execution | `cosmology_runner.ts` | Substrate Tier 3 |
| Pyodide asset sourcing | `PYODIDE_INDEX_URL` env / CDN default | **Gap â€” no build owner for local Pyodide** |
| cosmology_bundle in Expo dev | **None** â€” not in `AstroApp/assets` | **Gap** |

## 7.2 Runtime Integration Verdict

| Question | Verdict |
|----------|---------|
| Does Observatory bypass Runtime? | **No** â€” correctly uses facade â†’ RuntimeContractClient â†’ kernel |
| Does Runtime own Pyodide? | **No** â€” backend adapter delegates to substrate (by design) |
| Is Runtime 1.0 violated? | **No** â€” failure is below ABI in substrate/bootstrap |
| Is architecture wrong or incomplete? | **Incomplete** â€” substrate not aligned with offline/release asset model |

## 7.3 Architectural Hypothesis (Not Implemented â€” For OBS-1B Consideration)

> Runtime should own execution **routing and lifecycle coordination**; Pyodide/COSMOLOGY substrate should provide **engines** behind the cosmology backend without CDN dependencies in release mode.

**Audit support:** Partially supported. Runtime already coordinates lifecycle via `cosmologyBackend.initialize()`. What's missing is **offline-capable asset staging** for Pyodide + cosmology bundle, and **Metro-safe browser bootstrap** without Node dynamic imports in the bundled graph.

**Counter-evidence:** Duplicated runtime modules (canonical vs web shim) and cosmology bundle not mirrored to Expo assets are implementation gaps, not Runtime ABI defects.

## 7.4 Mistakes Eliminated vs Remaining

| Eliminated (R-3â€“R-5) | Remaining (OBS-1 scope) |
|----------------------|-------------------------|
| 6-level compatibility execute chain | Pyodide CDN dependency in release |
| Parallel runtime truth for readiness | Dual Pyodide module graph on web |
| UI probing WASM for health | cosmology_bundle not in Expo assets |
| queryEngine bypass of kernel | Metro static export rejects Node import in runtime.ts |
| | Build cannot complete â†’ no frontend artifacts |

## 7.5 Subsystem Owning Failure

```
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚  Observatory UI          [OK]           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚  Application SDK         [OK]           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚  Runtime 1.0 ABI         [OK]           â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚  Cosmology Backend       [OK â€” delegates]â”‚
â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¤
â”‚  Pyodide Bootstrap       [FAIL] â† HERE  â”‚
â”‚  Asset Pipeline          [GAP]          â”‚
â”‚  Metro/Expo Static Export[FAIL]         â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

---

# Section 8 â€” OBS-1B Readiness

OBS-1A is complete when the five audit questions are answered with evidence. **This document satisfies that bar.**

**Recommended OBS-1B focus areas (discovery complete â€” not in scope here):**

1. Unify Pyodide bootstrap to single Metro-safe web module (eliminate `runtime.ts:23` from web bundle graph)
2. Stage Pyodide runtime files + `cosmology_bundle.zip` for offline release (extend UAEC or Expo assets)
3. Resolve dual-module shim vs monorepo import split in `cosmologyBackend.ts`
4. Set `EXPO_PUBLIC_PYODIDE_INDEX_URL` to bundled path in release builds
5. Re-run release build to verify export + Observatory end-to-end

**No code changes were made in OBS-1A.**

---

## Related Documents

| Document | Relevance |
|----------|-----------|
| `docs/runtime/RUNTIME_SPECIFICATION.md` | Runtime layers â€” Observatory sits above Application SDK |
| `docs/runtime/RUNTIME_1_0_SNAPSHOT.md` | Certified execute chain |
| `docs/development/RUNTIME_OBSERVABILITY_AUDIT.md` | Prior note on `pyodide_web` orphan status (partially superseded â€” shims are active but split) |

---

*OBS-1A complete Â· Ready for OBS-1B repair phase*
