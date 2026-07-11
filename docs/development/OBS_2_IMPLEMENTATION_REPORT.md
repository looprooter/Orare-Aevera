# OBS-2 — Canonical Bootstrap Implementation Report

**Phase:** OBS-2 (Implementation)  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Prerequisites:** OBS-1A ✓, OBS-1B ✓  
**Date:** 2026-06-26

---

## Summary

OBS-2 converges the Observatory substrate implementation to the architecture defined in [OBSERVATORY_SUBSTRATE_ARCHITECTURE.md](./OBSERVATORY_SUBSTRATE_ARCHITECTURE.md). The split bootstrap path (`runtime.ts` Node fallbacks + Metro `pyodide_web` shims) is replaced by a **single canonical substrate singleton** with **platform-specific loaders** that never cross into the browser bundle graph.

**Verdict:** Success criteria met. Static Expo export completes; Runtime certification suites remain green.

---

## Architectural Changes

### 1. Canonical substrate interface

Introduced `wasm/pyodide_bridge/substrate/` as the sole backend boundary:

| Method | Role |
|--------|------|
| `initialize()` | Acquire Pyodide + mount COSMOLOGY (idempotent) |
| `execute(op, params)` | Run cosmology contract ops; return JSON envelope |
| `health()` | Substrate operational state |
| `status()` | Structural lifecycle state |
| `shutdown()` | Release cached interpreter |
| `resetForTests()` | Test isolation hook |

`cosmologyBackend.ts` now imports **only** from `substrate/` — not `runtime.ts`, not `cosmology_runner.ts`, not Pyodide types.

### 2. Single bootstrap path

- **Before:** `cosmologyBackend` → `runtime.ts` (Node `pathToFileURL` in graph); `cosmology_runner` → Metro-shimmed `runtime.web.ts` → **two `pyodidePromise` singletons**.
- **After:** Backend and runner both call `getCosmologySubstrate()` → **one `PyodideSubstrate` singleton**.

### 3. Metro-safe platform split

Node-only bootstrap moved behind platform suffix files (never imported by web bundles):

```
wasm/pyodide_bridge/platform/
  loadPyodide.web.ts   ← script-tag + indexURL (browser)
  loadPyodide.node.ts  ← node_modules/pyodide.mjs (Node/CI)
  loadPyodide.ts       ← default re-export (Node tests)

wasm/pyodide_bridge/mount/
  mountCosmology.web.ts   ← fetch zip + fflate (browser)
  mountCosmology.node.ts  ← repo walk / zip (Node)
  mountCosmology.ts       ← default re-export (Node tests)
  shared.ts               ← VFS rules + Python bridge wiring
```

Metro resolves `.web.ts` variants during web/static export. No `pathToFileURL()`, no `node:path` / `node:url` dynamic imports in the web graph.

### 4. Removed parallel Metro shims

Deleted `PYODIDE_WEB_SHIMS` from `metro.config.js`. The resolver no longer redirects `runtime` / `loader` to `AstroApp/src/engine/pyodide_web/*`.

Legacy `pyodide_web/*.web.ts` files now **re-export** the canonical substrate (deprecated, no independent state).

### 5. Lazy initialization preserved

Substrate initializes only when:

- Runtime routes first cosmology `executeQuery` → backend `initialize()` / `execute()`, or
- Direct test invocation (`test_pyodide_cosmology.ts`).

No bootstrap on UI mount, screen render, Runtime observation, or passive readiness checks. Runtime kernel / dispatcher code unchanged.

---

## Files Modified

| File | Change |
|------|--------|
| `wasm/pyodide_bridge/substrate/interface.ts` | **New** — substrate contract |
| `wasm/pyodide_bridge/substrate/pyodideSubstrate.ts` | **New** — Pyodide implementation + envelope logic |
| `wasm/pyodide_bridge/substrate/index.ts` | **New** — singleton exports |
| `wasm/pyodide_bridge/platform/loadPyodide.{web,node,ts}` | **New** — platform loaders |
| `wasm/pyodide_bridge/mount/{shared,mountCosmology.web,mountCosmology.node,mountCosmology.ts}` | **New** — platform mounts |
| `wasm/pyodide_bridge/runtime.ts` | Compat re-exports; deprecated `getPyodideRuntime()` |
| `wasm/pyodide_bridge/loader.ts` | Re-export mount module |
| `wasm/pyodide_bridge/cosmology_runner.ts` | Delegates to `getCosmologySubstrate()` |
| `wasm/pyodide_bridge/index.ts` | Export substrate + compat runtime |
| `AstroApp/src/engine/runtime/backends/cosmologyBackend.ts` | Substrate-only dependency |
| `AstroApp/metro.config.js` | Removed web shims; platform-aware monorepo resolve |
| `AstroApp/src/engine/pyodide_web/runtime.web.ts` | Re-export substrate (deprecated) |
| `AstroApp/src/engine/pyodide_web/loader.web.ts` | Re-export loader (deprecated) |

**Not modified (Runtime 1.0 frozen):** `RuntimeKernel`, `Dispatcher`, `RuntimeContractClient`, `facade`, backend routing table, certification documents.

---

## Singleton Verification

| Consumer | Import path | Singleton |
|----------|-------------|-----------|
| `cosmologyBackend.ts` | `getCosmologySubstrate()` | `PyodideSubstrate` module singleton |
| `cosmology_runner.ts` | `getCosmologySubstrate()` | Same instance |
| `pyodide_web/runtime.web.ts` | Re-export substrate | Same instance (if legacy import) |

`resetCosmologySubstrateForTests()` nulls the singleton; backend `resetForTests()` delegates to it.

---

## Bootstrap Verification

| Check | Result |
|-------|--------|
| `npm run test:pyodide-cosmology` | ✓ `PYODIDE_COSMOLOGY_OK` |
| `npx expo export -p web` | ✓ Exported to `AstroApp/dist` (no Metro `SyntaxError` on `pathToFileURL`) |
| Web bundle contains `getCosmologySubstrate` | ✓ Confirmed in `entry-*.js` |
| Web bundle contains `pathToFileURL` from pyodide bootstrap | ✓ Absent |
| `test_runtime_abi_semantics.ts` | ✓ |
| `test_runtime_kernel.ts` | ✓ |
| `test_operation_dispatcher.ts` | ✓ |
| `test_backend_registry.ts` | ✓ |
| `test_strict_contract_null_behavior.ts` | ✓ |
| `test_runtime_observation_certification.ts` | ✓ `RUNTIME_OBSERVATION_FREEZE_CERTIFICATION_OK` |

Execution chain (unchanged at Runtime layer):

```
Observatory → facade → RuntimeContractClient → RuntimeKernel.executeQuery()
  → cosmologyBackend → getCosmologySubstrate() → Pyodide → COSMOLOGY
```

---

## Runtime Invariants Preserved

- Runtime ABI (`public.ts` Tier 1) — unchanged  
- `executeQuery` lazy backend init semantics — unchanged  
- `status()` / `health()` passive observation — unchanged  
- Dispatcher routing table — unchanged  
- Backend adapter contract (`initialize`, `execute`, `health`, `status`, `shutdown`) — unchanged at Runtime boundary; implementation now delegates to substrate interface  
- Certification documents — not modified  

---

## Remaining Work (OBS-3)

OBS-2 explicitly did **not** implement:

1. **Offline Pyodide asset staging** — `cosmology_bundle.zip` still fetched from `/artifacts/pyodide/` or CDN at runtime  
2. **Local `pyodide.js` in `AstroApp/assets`** — jsDelivr default in `PYODIDE_INDEX_URL` retained  
3. **`mirror_unified_to_expo()` bundle mirroring** — build pipeline asset topology  
4. **Release distribution redesign** — no packaging changes  
5. **Substrate lifecycle certification** (OBS-4) — formal freeze / certification suite  
6. **Observatory 1.0 freeze** (OBS-5)  

OBS-3 should make release/offline targets independent of ambient network while keeping the OBS-2 substrate interface stable.

---

## Guiding Principle (Confirmed)

| Phase | Role |
|-------|------|
| OBS-1A | Discovered reality |
| OBS-1B | Defined architecture |
| **OBS-2** | **Made reality match architecture** |
