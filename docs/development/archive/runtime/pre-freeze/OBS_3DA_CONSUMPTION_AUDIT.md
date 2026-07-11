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
# OBS-3DA â€” Runtime Bundle Consumption Audit

**Phase:** OBS-3DA (Architecture audit only Â· No code changes)  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Date:** 2026-07-09

**Prerequisites:**

- OBS-1A Observatory Bootstrap Audit âœ“  
- OBS-1B Observatory Substrate Architecture âœ“  
- OBS-2 Canonical Bootstrap Implementation âœ“  
- OBS-3A Runtime Artifact Audit âœ“  
- OBS-3B Runtime Artifact Specification âœ“  
- OBS-3C Runtime Bundle Distribution Pipeline âœ“  

**Next phase:** OBS-3D â€” ResolvedRuntimeBundle injection (implementation)

This audit answers:

> **Where does execution still discover runtime artifacts instead of consuming a resolved runtime bundle?**

OBS-3C created distribution outputs and `resolve_bundle(shell)` in Python. **No TypeScript/JavaScript execution path consumes them yet.** Substrates still use pre-OBS-3C discovery logic.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Current Resolution Topology](#2-current-resolution-topology)
3. [Runtime Discovery Violations](#3-runtime-discovery-violations)
4. [Shell Comparison](#4-shell-comparison)
5. [Backend / Substrate Boundary Audit](#5-backend--substrate-boundary-audit)
6. [Environment Variable Audit](#6-environment-variable-audit)
7. [Failure Mode Audit](#7-failure-mode-audit)
8. [OBS-3C Integration Verification](#8-obs-3c-integration-verification)
9. [Migration Target Map](#9-migration-target-map)
10. [OBS-3DA Findings](#10-obs-3da-findings)

---

## 1. Executive Summary

### Target architecture (OBS-3B / OBS-3D)

```
Build â†’ Distribution â†’ Shell â†’ ResolvedRuntimeBundle â†’ Substrate
```

**Law S16:** Substrates consume resolved bundles. They do not discover artifact topology.

### Current reality (post-OBS-3C)

```
Build â†’ Distribution â†’ Shell (runtime_bundle staged)
                              â†“ (not wired)
Runtime â†’ Backend â†’ Substrate â†’ Artifact discovery (legacy paths)
```

| Layer | OBS-3C status | OBS-3D status |
|-------|---------------|---------------|
| Distribution (`buildlib/runtime_bundle.py`) | âœ“ Assembles + stages bundles | N/A |
| Shell staging (`AstroApp/assets/runtime_bundle/`, etc.) | âœ“ Present after assembly | Not consumed at runtime |
| TypeScript bundle resolver | âœ— **Does not exist** | OBS-3DB |
| Substrate injection | âœ— **Not implemented** | OBS-3DC |
| Legacy discovery removal | âœ— **Fully active** | OBS-3DD |

### Headline violations

1. **Dual artifact topology** â€” OBS-3C stages `runtime_bundle/`; execution still reads legacy `/assets/wasm/` UAEC layout and CDN Pyodide.
2. **Zero TS references to `runtime_bundle`** â€” grep across `AstroApp/src` finds no consumption of OBS-3C outputs.
3. **Calendar discovery in Application SDK** â€” `resolveEngineArtifacts()` owns path resolution; not the distribution layer.
4. **Cosmology discovery in substrate** â€” `loadPyodide.web.ts` defaults to jsDelivr; `mountCosmology.web.ts` defaults to `/artifacts/pyodide/cosmology_bundle.zip`.
5. **Metro serves legacy UAEC only** â€” `metro.uaecHost.js` has no `runtime_bundle` routes.

---

## 2. Current Resolution Topology

### 2.1 Master artifact table

| Artifact | Current owner (decision) | Resolver | Consumer | Path source today |
|----------|--------------------------|----------|----------|-------------------|
| `engine.wasm` | `resolveEngineArtifacts` (App SDK) | `loadWasmFromUaecBundle()` | `calendarBackend` â†’ `instantiateWasmEngine` | Web: `fetch("/assets/wasm/engine.wasm")`; Native: `require("../../assets/wasm/engine.wasm")` + expo-asset |
| `wasmManifest.json` | `resolveEngineArtifacts` | Bundled import or web fetch | `resolveEngineArtifacts`, `getAevaraState`, attestation | `@/assets/wasmManifest.json` or `/assets/wasmManifest.json` |
| `aevara_state.json` | `resolveEngineArtifacts` | Bundled import or web fetch | Same | `@/assets/aevara_state.json` or `/assets/aevara_state.json` |
| `artifact_pack.json` | Build (embedded in WASM) | N/A at TS runtime | WASM binary only | Provenance copy at `/assets/artifact_pack.json` (Metro host); **not read by app code** |
| `release.lock.json` | `resolveEngineArtifacts` | Web fetch (release mode) | `resolveEngineArtifacts` policy | `/assets/release.lock.json` |
| `pyodide.js` | Pyodide substrate | `loadPyodide.web.ts` | `pyodideSubstrate` â†’ `loadPyodideInstance()` | CDN: `PYODIDE_INDEX_URL` + `pyodide.js` script tag |
| `pyodide.wasm` | Pyodide substrate | Pyodide loader internals | Same | Fetched by Pyodide from `indexURL` (CDN) |
| Python stdlib | Pyodide substrate | Pyodide loader internals | Same | CDN fetch by Pyodide |
| wheels | Pyodide substrate | Pyodide loader / micropip | Same | CDN or lock-driven fetch |
| `cosmology_bundle.zip` | Pyodide substrate mount | `mountCosmology.web.ts` | `pyodideSubstrate` â†’ `mountCosmologySource()` | `fetch("/artifacts/pyodide/cosmology_bundle.zip")` or env override |
| Runtime bundle `manifest.json` | Distribution (OBS-3C) | **None at runtime** | **None** | `AstroApp/assets/runtime_bundle/manifest.json` (staged, unused) |
| Staged Pyodide in bundle | Distribution (OBS-3C) | **None at runtime** | **None** | `runtime_bundle/engines/cosmology/pyodide/*` (staged, unused) |

### 2.2 Calendar execution chain (current)

```
facade.ts
  â†’ RuntimeContractClient
  â†’ RuntimeKernel.executeQuery()
  â†’ calendarBackend.initialize() / execute()
  â†’ resolveEngineArtifacts()          â† DISCOVERY (App SDK, not Runtime ABI)
      â†’ UAEC_PATHS (/assets/*)
      â†’ Platform.OS branch (web fetch vs expo require)
  â†’ instantiateWasmEngine(engineWasm)
  â†’ executeWasmQuery()
```

**artifact_pack** is embedded in WASM at compile time (`wasm/src/calendar_artifact.rs` `include_str!`). TS never loads it for execution.

### 2.3 Cosmology execution chain (current)

```
facade.ts
  â†’ RuntimeContractClient
  â†’ RuntimeKernel.executeQuery()
  â†’ cosmologyBackend.initialize() / execute()
  â†’ getCosmologySubstrate()            â† singleton, no bundle handle
      â†’ loadPyodideInstance()          â† DISCOVERY
          Web: loadPyodide.web.ts â†’ PYODIDE_INDEX_URL â†’ CDN script
          Node: loadPyodide.node.ts â†’ node_modules/pyodide
      â†’ mountCosmologySource()         â† DISCOVERY
          Web: fetch zip URL default /artifacts/pyodide/...
          Node: repo walk or same URL
      â†’ substrate.execute()
```

### 2.4 OBS-3C target chains (not implemented)

**Calendar:**

```
calendarBackend â†’ ResolvedRuntimeBundle.engines.calendar â†’ WASM substrate bootstrap
```

**Cosmology:**

```
cosmologyBackend â†’ ResolvedRuntimeBundle.engines.cosmology â†’ Pyodide substrate bootstrap
```

---

## 3. Runtime Discovery Violations

### 3.1 Classification key

| Severity | Meaning |
|----------|---------|
| **Release blocker** | Active in `release` / `wasm` production execution |
| **Dev-only** | Allowed under explicit dev/test policy |
| **Migration candidate** | Must change in OBS-3D |

### 3.2 Calendar / WASM violations

| Pattern | Location | Severity | Notes |
|---------|----------|----------|-------|
| Hardcoded `UAEC_PATHS` | `resolveEngineArtifacts.ts:24-29` | Migration candidate | `/assets/wasm/engine.wasm`, manifests, release.lock |
| `fetch("/assets/...")` | `resolveEngineArtifacts.ts:130-146` | Migration candidate | Web shell discovery |
| `require("../../assets/wasm/engine.wasm")` | `resolveEngineArtifacts.ts:155` | Migration candidate | Expo native discovery |
| Bundled JSON imports | `resolveEngineArtifacts.ts:10-11` | Migration candidate | Metro bundle-time paths |
| `resolveAssetUrl(window.location)` | `resolveEngineArtifacts.ts:86-91` | Migration candidate | Shell-relative URL construction |
| `labelSource()` host heuristics | `resolveEngineArtifacts.ts:93-105` | Dev-only / diagnostic | `tauri.localhost`, `expo`, `web` |
| `wasmPath` Node override | `resolveEngineArtifacts.ts:335-336`, `calendarBackend.ts` | Dev-only | Tests (`dist/artifacts/wasm/`) |
| Metro UAEC middleware | `metro.uaecHost.js:11-17` | Dev-only | Serves legacy `/assets/*` in dev |
| `getAevaraState` â†’ `resolveEngineArtifacts` | `getAevaraState.ts:15` | Migration candidate | Indirect discovery |
| `RuntimeIdentityScreen` â†’ `resolveEngineArtifacts` | `RuntimeIdentityScreen.tsx:31` | Migration candidate | UI triggers discovery (observation-adjacent) |

### 3.3 Cosmology / Pyodide violations

| Pattern | Location | Severity | Notes |
|---------|----------|----------|-------|
| `PYODIDE_INDEX_URL` CDN default | `wasm/pyodide_bridge/types.ts:17-19` | **Release blocker** | `https://cdn.jsdelivr.net/pyodide/v0.27.7/full/` |
| CDN script injection | `loadPyodide.web.ts:21-27` | **Release blocker** | Bypasses offline fetch guard |
| `loadPyodide({ indexURL })` from CDN | `loadPyodide.web.ts:36-37` | **Release blocker** | Substrate chooses index |
| `EXPO_PUBLIC_PYODIDE_INDEX_URL` | `types.ts:18` | Migration candidate | Env override of CDN |
| Default cosmology zip URL | `mountCosmology.web.ts:42-45` | **Release blocker** | `/artifacts/pyodide/cosmology_bundle.zip` |
| `EXPO_PUBLIC_PYODIDE_COSMOLOGY_BUNDLE_URL` | `mountCosmology.web.ts:43` | Migration candidate | Env override |
| Repo root walk | `mountCosmology.node.ts:75-88, 100-107` | Dev-only | Node tests / CI |
| `node_modules/pyodide` dynamic import | `loadPyodide.node.ts:11-17` | Dev-only | Node tests; **resolved on native Metro** if platform file wrong |
| `getCosmologySubstrate()` no bundle param | `substrate/pyodideSubstrate.ts`, `cosmologyBackend.ts` | Migration candidate | No injection point |

### 3.4 Patterns not yet violations (correct layer)

| Pattern | Location | Assessment |
|---------|----------|------------|
| `RuntimeKernel` routing | `RuntimeKernelCore.ts` | âœ“ Does not load artifacts |
| `cosmologyBackend` substrate interface only | `cosmologyBackend.ts` | âœ“ No Pyodide paths in backend (substrate discovers) |
| `public.ts` Tier 3 comment | `runtime/public.ts:17` | Documents artifact resolution as Tier 3 (private) â€” injection belongs below Runtime ABI |
| Observatory UI | `ObservatoryScreen.tsx` | âœ“ No artifact paths (OBS-1A confirmed) |

### 3.5 Offline guard interaction

`offlineGuardCore.ts` blocks remote `fetch()` in `release`/`wasm` modes but:

- **Does not block** `<script src="https://cdn.jsdelivr.net/...">` (`loadPyodide.web.ts`)
- **Allows** same-origin fetch (including `/artifacts/pyodide/...` if served)
- **Does not know** `runtime_bundle/` paths â€” `/assets/runtime_bundle/` is under `/assets/` prefix and would be allowed if fetched

Certified offline cosmology still fails today because Pyodide loads from CDN via script tag, not because fetch guard blocks bundle zip alone.

---

## 4. Shell Comparison

### 4.1 Expo (mobile, `EXPO_PUBLIC_RUNTIME_MODE=wasm`)

| Aspect | Current | OBS-3C staged | Consumed at runtime? |
|--------|---------|---------------|---------------------|
| Calendar WASM | `AstroApp/assets/wasm/engine.wasm` (EAS prebuild) | Also in `assets/runtime_bundle/engines/calendar/` | Legacy path only |
| Manifests | `AstroApp/assets/*.json` | Duplicated in `runtime_bundle/` | Legacy bundled imports |
| Cosmology zip | Not in legacy Expo assets | `runtime_bundle/engines/cosmology/cosmology_bundle.zip` | **Neither** â€” substrate uses fetch URL |
| Pyodide | CDN (web loader if web; Node loader risk on native) | `runtime_bundle/engines/cosmology/pyodide/` | **Neither** |
| Metro | Bundles assets; UAEC host for web dev | Full `runtime_bundle/` tree in assets | Not referenced in TS |
| Initialization | Lazy on first `executeQuery` | N/A | No bundle bootstrap |

**Target handle:** `ResolvedRuntimeBundle` from `assets/runtime_bundle/` via shell bootstrap (file URIs / expo-asset on bundle members).

### 4.2 Web (static export, `release`)

| Aspect | Current | OBS-3C staged | Consumed at runtime? |
|--------|---------|---------------|---------------------|
| Calendar WASM | `fetch("/assets/wasm/engine.wasm")` | `assets/runtime_bundle/engines/calendar/engine.wasm` | Legacy `/assets/wasm/` only |
| Manifests | Bundled or fetch `/assets/*.json` | In `runtime_bundle/engines/calendar/` | Legacy paths |
| `release.lock` | `fetch("/assets/release.lock.json")` | `runtime_bundle/witnesses/release.lock.json` (when built) | Legacy path only |
| Cosmology zip | `fetch("/artifacts/pyodide/cosmology_bundle.zip")` | `runtime_bundle/engines/cosmology/` + legacy mirror | Discovery default URL |
| Pyodide | CDN via script tag | Staged under `runtime_bundle/` | CDN only |
| Export layout | `dist/artifacts/frontend/` | `.../assets/runtime_bundle/` | Not wired |

**Target handle:** `ResolvedRuntimeBundle` resolved from `window.location` + `assets/runtime_bundle/manifest.json`.

### 4.3 Desktop (Tauri)

| Aspect | Current | OBS-3C staged | Consumed at runtime? |
|--------|---------|---------------|---------------------|
| Calendar | Same as web (`tauri.localhost` / embedded dist) | `desktop/assets/runtime_bundle/` | Legacy `/assets/` |
| Host detection | `labelSource()` â†’ `"tauri"` | N/A | Heuristic, not bundle-based |
| Offline guard | Allows `tauri.localhost`, `asset.localhost` | N/A | Compatible with local bundle fetch |
| FPR / TER / release.lock | Desktop build witnesses | Copied to `runtime_bundle/witnesses/` when present | Legacy release.lock path |

**Target handle:** `ResolvedRuntimeBundle` from embedded `frontend/dist/assets/runtime_bundle/`.

### 4.4 Shell summary table

| Shell | Artifact source (execution today) | Current resolution | Target bundle handle |
|-------|-----------------------------------|--------------------|----------------------|
| **Expo native** | `assets/wasm/` + bundled JSON | expo-asset + require | `ResolvedRuntimeBundle` â†’ calendar file URIs; cosmology from bundle |
| **Web release** | `/assets/wasm/`, `/artifacts/pyodide/`, CDN | fetch + script tag | `ResolvedRuntimeBundle` from `assets/runtime_bundle/` |
| **Tauri** | Embedded frontend `/assets/` | fetch (local origin) | Same as web, embedded bundle root |
| **Metro dev** | UAEC host `/assets/*` | HTTP middleware | Dev: relaxed; optional bundle host |
| **Node tests** | `wasmPath`, repo walk, `node_modules` | Test overrides | `ResolvedRuntimeBundle` fixture or explicit test injection |

---

## 5. Backend / Substrate Boundary Audit

### 5.1 Expected ownership (OBS-1B / OBS-3B)

```
Distribution â†’ Shell â†’ ResolvedRuntimeBundle â†’ Substrate
Runtime â†’ Backend â†’ Substrate (interface only)
```

### 5.2 Violations

| Violation | Current | Required |
|-----------|---------|----------|
| **App SDK owns calendar paths** | `resolveEngineArtifacts` in `@/engine/` (above Runtime public ABI) | Shell bootstrap resolves bundle; calendar substrate receives handles |
| **Substrate owns Pyodide topology** | `loadPyodide.web.ts`, `mountCosmology.web.ts` choose CDN/URL | Substrate receives `ResolvedRuntimeBundle.engines.cosmology` |
| **Backend indirectly triggers discovery** | `calendarBackend` calls `resolveEngineArtifacts()` | Backend calls substrate `initialize(resolvedHandles)` |
| **Runtime knows test wasmPath** | `RuntimeKernelCore` passes `params.wasmPath` to calendar backend | Dev-only; keep behind test harness, not release |
| **UI triggers artifact load** | `RuntimeIdentityScreen` calls `resolveEngineArtifacts()` | Should use Runtime truth / projections only |
| **Observation reads artifact cache** | `getCachedEngineArtifacts()` in attestation/truth | Acceptable if populated via bundle bootstrap before observation |

### 5.3 Non-violations (preserve in OBS-3D)

| Component | Behavior | Verdict |
|-----------|----------|---------|
| `cosmologyBackend` | Delegates to `getCosmologySubstrate()` only | âœ“ Backend boundary correct; substrate needs injection |
| `RuntimeKernel` | Routes ops, lazy-inits backends | âœ“ No artifact paths |
| `RuntimeContractClient` | Envelope parse, offline guard install | âœ“ Not artifact topology |
| `wasm/src/lib.rs` | Rejects cosmology ops | âœ“ WASM substrate scope correct |

---

## 6. Environment Variable Audit

| Variable | Purpose | Current layer | OBS-3D action |
|----------|---------|---------------|---------------|
| `EXPO_PUBLIC_RUNTIME_MODE` | `dev` / `release` / `wasm` | App config / facade routing | **Keep** â€” mode selection, not artifact paths |
| `EXPO_PUBLIC_PYODIDE_INDEX_URL` | Override Pyodide CDN | Substrate (`types.ts`) | **Remove from release** â€” dev/test only |
| `EXPO_PUBLIC_PYODIDE_COSMOLOGY_BUNDLE_URL` | Override cosmology zip URL | Substrate mount | **Remove from release** â€” dev/test only |
| `EXPO_PUBLIC_API_URL` | Dev HTTP API | App SDK | **Keep dev-only** (already stripped in release build) |
| `EXPO_PUBLIC_COSMIC_API_URL` | Dev HTTP API | App SDK | **Keep dev-only** |
| `EXPO_PUBLIC_WASM_ENGINE_DEBUG` | WASM resolve logging | `wasmEngine.ts` | **Keep** â€” diagnostic only |
| `PYODIDE_COSMOLOGY_REPO_ROOT` | Node repo walk | `mountCosmology.node.ts` | **Keep dev/test only** |
| `EXPO_NO_DOTENV` | Prevent .env leak in EAS | Build / EAS | **Keep** |
| `ORAE_SKIP_ARTIFACT_VERIFY` | Build gate skip | Build CI | **Keep** â€” build only |

No runtime variable today points at `runtime_bundle/`. OBS-3D should **not** add `EXPO_PUBLIC_*` bundle path overrides for certified release â€” bundle root should be resolved by shell bootstrap from known staged layout.

---

## 7. Failure Mode Audit

### 7.1 Current vs target messages

| Condition | Current failure | Target failure (OBS-3D) |
|-----------|-----------------|-------------------------|
| Missing WASM | `[Aevara] UAEC artifact missing at /assets/wasm/engine.wasm (404)` | `ResolvedRuntimeBundle missing calendar engine handle` |
| Missing manifest | Same pattern for `/assets/wasmManifest.json` | `ResolvedRuntimeBundle missing calendar manifest handle` |
| Missing release.lock | `/assets/release.lock.json` 404 | `ResolvedRuntimeBundle missing release witness` (release web) |
| Pyodide CDN down | `Failed to load Pyodide from https://cdn.jsdelivr.net/...` | `Pyodide engine package unavailable in runtime bundle` |
| Missing cosmology zip | `Failed to fetch COSMOLOGY Pyodide bundle: /artifacts/pyodide/...` | `ResolvedRuntimeBundle missing cosmology scientific package` |
| Witness mismatch | Various `WASM_FATAL_*` / warn-only SHA drift | `bundle_manifest.sha256 mismatch` / explicit witness errors |
| Offline + CDN | Script load or blocked Pyodide fetch | Should not occur after injection |
| Native cosmology | Node `loadPyodide` on RN | Bundle-local Pyodide bootstrap |

### 7.2 Failure ownership

| Layer | Owns failure today | Should own after OBS-3D |
|-------|-------------------|-------------------------|
| Shell bootstrap | N/A (missing) | Bundle not staged / manifest unreadable |
| Distribution | Build-time only | Witness generation (already OBS-3C) |
| Substrate | CDN 404, zip 404, invalid WASM | Invalid handle, corrupt member bytes |
| Backend | Propagates substrate errors | Unchanged |
| Runtime | Routes errors | Unchanged |

---

## 8. OBS-3C Integration Verification

Verified in workspace at audit time (post-OBS-3C assembly):

### 8.1 Staged bundle locations

| Location | Status |
|----------|--------|
| `dist/runtime_bundle/` | Present after `assemble_runtime_bundle.py` |
| `AstroApp/assets/runtime_bundle/` | âœ“ Present (`manifest.json` confirmed) |
| `dist/artifacts/frontend/assets/runtime_bundle/` | Present after web staging |
| `dist/artifacts/desktop/assets/runtime_bundle/` | Present after desktop staging |

### 8.2 Bundle contents (Expo copy)

| Member | Present in `AstroApp/assets/runtime_bundle/` |
|--------|-----------------------------------------------|
| `manifest.json` | âœ“ `orae-runtime-bundle/v1` |
| `engines/calendar/engine.wasm` | âœ“ |
| `engines/calendar/wasmManifest.json` | âœ“ |
| `engines/cosmology/cosmology_bundle.zip` | âœ“ |
| `engines/cosmology/pyodide/pyodide.js` | âœ“ |
| `engines/cosmology/pyodide/pyodide.wasm` | âœ“ |
| `engines/cosmology/pyodide/stdlib/` | âœ“ |
| `engines/cosmology/pyodide/pyodide_runtime_provenance.json` | âœ“ |
| `witnesses/uaec_manifest.json` | âœ“ |
| `witnesses/bundle_manifest.sha256` | âœ“ |

### 8.3 Distribution API (Python only)

| API | Status |
|-----|--------|
| `RuntimeBundleBuilder.assemble_bundle()` | âœ“ `buildlib/runtime_bundle.py` |
| `resolve_bundle(shell)` | âœ“ Returns `orae-resolved-runtime-bundle/v1` descriptor |
| `stage_shell_bundle(expo\|web\|desktop)` | âœ“ |
| `assert_shell_bundle_parity()` | âœ“ Tested |

### 8.4 Execution integration gap

| Check | Result |
|-------|--------|
| TypeScript `ResolvedRuntimeBundle` type | **Missing** |
| TS bundle resolver | **Missing** |
| Shell bootstrap wiring | **Missing** |
| Substrate accepts bundle handle | **Missing** |
| `grep runtime_bundle` in `AstroApp/src` | **0 matches** |

**Conclusion:** OBS-3C distribution is complete; OBS-3D consumption is **entirely greenfield** on the TypeScript side.

---

## 9. Migration Target Map

OBS-3D sub-phases mapped to audit findings:

### OBS-3DB â€” Injection Contract

| Deliverable | Maps from |
|-------------|-----------|
| `ResolvedRuntimeBundle.ts` | Python `resolve_bundle()` shape (`buildlib/runtime_bundle.py:363-386`) |
| Shell bootstrap resolver | Per-shell bundle root discovery |
| Witness verification hooks | `bundle_witness`, `pyodide_runtime_provenance.json` |

### OBS-3DC â€” Substrate Migration

| Current file | Change |
|--------------|--------|
| `resolveEngineArtifacts.ts` | Release: consume `bundle.engines.calendar`; dev: legacy or fixture |
| `calendarBackend.ts` | `initialize(bundleHandles)` instead of `resolveEngineArtifacts()` |
| `loadPyodide.web.ts` | `indexURL` from `bundle.engines.cosmology.pyodide_index_dir` |
| `mountCosmology.web.ts` | Load zip from `bundle.engines.cosmology.cosmology_bundle` (file fetch / bytes) |
| `pyodideSubstrate.ts` | Accept optional `ResolvedRuntimeBundle` at construction/init |
| `cosmologyBackend.ts` | Pass bundle handle from bootstrap into substrate |
| `getCosmologySubstrate()` | Singleton wired with bundle from shell init |

### OBS-3DD â€” Release Path Cleanup

| Remove / gate (release only) | Location |
|------------------------------|----------|
| `PYODIDE_INDEX_URL` CDN default | `types.ts`, `loadPyodide.web.ts` |
| `/artifacts/pyodide/` default | `mountCosmology.web.ts` |
| `EXPO_PUBLIC_PYODIDE_*` | Certified release builds |
| `UAEC_PATHS` hardcoded `/assets/wasm/` | `resolveEngineArtifacts.ts` (replace with bundle handles) |
| Repo walk default | `mountCosmology.node.ts` (test-only) |

### OBS-3DE â€” Shell Integration

| Shell | Bootstrap entry | Bundle root |
|-------|-----------------|-------------|
| Expo | App entry / Runtime bootstrap | `assets/runtime_bundle/` |
| Web | Static export bootstrap | `assets/runtime_bundle/` relative URL |
| Desktop | Tauri embedded bootstrap | `frontend/dist/assets/runtime_bundle/` |

### OBS-3DF â€” Certification Tests (pre-OBS-3E)

| Test | Proves |
|------|--------|
| Bundle injection parity | Same bundle â†’ identical `CosmicState` / calendar ops |
| Missing calendar handle | Clear error, not UAEC 404 |
| Missing Pyodide handle | Clear error, not jsDelivr message |
| Witness mismatch | `bundle_manifest.sha256` failure |

---

## 10. OBS-3DA Findings

### 10.1 Current artifact resolution topology

Execution uses **two parallel topologies**:

1. **Legacy UAEC layout** (`/assets/wasm/`, bundled JSON) for calendar â€” implemented in `resolveEngineArtifacts.ts`, consumed by `calendarBackend`.
2. **Substrate discovery** (CDN Pyodide + `/artifacts/pyodide/` zip) for cosmology â€” implemented in `wasm/pyodide_bridge/platform/` and `mount/`, consumed by `pyodideSubstrate`.

OBS-3C added a **third topology** (`runtime_bundle/`) that is **staged but not consumed**.

### 10.2 Remaining substrate discovery paths

**Calendar (6 release paths + 2 dev):**

- `UAEC_PATHS` constant paths
- Web `fetch("/assets/...")`
- Expo `require("../../assets/wasm/engine.wasm")`
- Bundled `@/assets/*.json` imports
- `release.lock` fetch path
- `resolveAssetUrl` relative to `window.location`

**Cosmology (4 release blockers + 3 dev):**

- CDN `PYODIDE_INDEX_URL` default
- Script tag CDN load
- Default `/artifacts/pyodide/cosmology_bundle.zip`
- Pyodide internal CDN fetches for stdlib/wheels
- (Dev) repo walk, `node_modules`, env overrides

### 10.3 Required OBS-3D migration targets

1. **Create TypeScript `ResolvedRuntimeBundle`** mirroring Python `resolve_bundle()` (OBS-3DB).
2. **Shell bootstrap** resolves bundle root â†’ descriptor before first backend init (OBS-3DE).
3. **Inject into substrates** â€” calendar and Pyodide init from handles only (OBS-3DC).
4. **Gate legacy discovery** behind `dev` / test harness (OBS-3DD).
5. **Metro / static server** â€” serve or bundle `runtime_bundle` for web dev (OBS-3DE).
6. **Deprecate dual staging** â€” long-term: single `runtime_bundle/` source; interim: both layouts during migration.

### 10.4 Blockers before implementation

| Blocker | Severity | Notes |
|---------|----------|-------|
| No TS bundle resolver | **Must fix in OBS-3DB** | Python API exists; needs TS port or JSON load at bootstrap |
| No injection point on substrate singleton | **Must fix in OBS-3DC** | `getCosmologySubstrate()` has no bundle parameter |
| `resolveEngineArtifacts` is App SDK, not Runtime | Design choice | Keep out of Runtime public ABI; inject at bootstrap layer |
| Native Pyodide platform files | **Risk** | Metro may still resolve `loadPyodide.node.ts` on iOS/Android â€” OBS-3DC must add `.ios.ts`/`.android.ts` or bundle-only loader |
| Offline guard vs script tags | **Risk** | CDN script bypasses guard until `loadPyodide.web.ts` uses local bundle |
| Legacy `/assets/wasm/` still staged by EAS | Transitional | EAS `prebuildCommand` stages mobile WASM separately from bundle consumption |

**No architectural blockers** â€” OBS-3B/3C provide the specification and artifacts. OBS-3D is mechanical migration.

### 10.5 Non-goals confirmed (this audit)

- âœ— No code changes in OBS-3DA  
- âœ— No substrate modification  
- âœ— No Runtime ABI changes  
- âœ— No CDN removal yet  
- âœ— No offline certification (OBS-3E)  

---

## Cross-References

| Document | Role |
|----------|------|
| [RUNTIME_ARTIFACT_SPECIFICATION.md](./RUNTIME_ARTIFACT_SPECIFICATION.md) | Target architecture (OBS-3B) |
| [RUNTIME_DISTRIBUTION_SPECIFICATION.md](./RUNTIME_DISTRIBUTION_SPECIFICATION.md) | OBS-3C pipeline |
| [RUNTIME_BUNDLE_FORMAT.md](./RUNTIME_BUNDLE_FORMAT.md) | Bundle layout + `ResolvedRuntimeBundle` Python schema |
| [RUNTIME_ARTIFACT_AUDIT.md](../development/RUNTIME_ARTIFACT_AUDIT.md) | Pre-3C distribution reality (OBS-3A) |
| [OBS_2_IMPLEMENTATION_REPORT.md](../development/OBS_2_IMPLEMENTATION_REPORT.md) | Substrate bootstrap baseline |

---

## Guiding Principle

OBS-3C built the machine that creates the complete runtime. **OBS-3D must connect that machine to execution** so substrates stop discovering and start consuming.

> Substrates execute resolved artifacts. They do not locate artifacts.

Once OBS-3DA findings are implemented, OBS-3E becomes certification â€” not discovery.
