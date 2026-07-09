# Runtime 1.0 ABI Contract

> **Historical / transitional.** Superseded by canonical documentation:
> [RUNTIME_SPECIFICATION.md](../runtime/RUNTIME_SPECIFICATION.md) ·
> [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md)
>
> Retained as R-5C implementation record only.

**Phase R-5C** · Mechanical migration + ABI hardening  
**Date:** 2026-07-08  
**Authority:** R-5B Runtime Public API Design (frozen) · R-3 Execution · R-4 Observation

---

## Canonical Import Path

```typescript
import { getRuntimeKernel, collectRuntimeTruth, ... } from "@/engine/runtime/public";
```

This barrel is the **sole supported Runtime entry point** for infrastructure consumers (providers, certification, contract shell internals calling the kernel).

Application UI should use `@/engine/facade` or `@/engine/runtimeContractClient` for execution — not the kernel directly.

---

## ABI Independence from File Structure (R-5C.2)

The Runtime ABI is defined by:

1. Symbols exported from `@/engine/runtime/public`
2. Documented semantics below

It is **not** defined by:

- Directory layout under `engine/runtime/`
- Internal module filenames
- Backend implementation organization

Future internal refactors (dispatcher, registry, backends, substrate) are legal when they preserve exported behavior.

---

## ABI Rule (R-5C.3)

> **The Runtime ABI exposes behavior, never implementation ownership.**

| May change without ABI break | May not change without Runtime 2.0 |
|------------------------------|-------------------------------------|
| Dispatcher implementation | `RuntimeKernel` method semantics |
| Registry wiring | `collectRuntimeTruth()` passivity |
| Backend file organization | Projection function purity |
| WASM/Pyodide cache strategy | Contract envelope routing rules |
| Internal module paths | Tier 1 type shapes |

Public documentation must not name internal modules as contractual requirements.

---

## Dependency Hierarchy (R-5C.7)

```
UI (screens, components)
        ↓
Application SDK (facade, runtimeContractClient, calendarApi)
        ↓
Runtime Public API (@/engine/runtime/public)
        ↓
Runtime Internals (dispatcher, registry, backends, contract shell)
        ↓
Backends (calendar, cosmology adapters)
        ↓
Substrate (wasmEngineCore, pyodide_bridge, artifact resolution)
```

No layer may bypass the layer immediately below it.

---

## Tier 1 Semantic Contracts (R-5C.4)

### `getRuntimeKernel().status()`

| Guarantee | Detail |
|-----------|--------|
| Synchronous | Returns immediately |
| Deterministic | Snapshot of kernel + backend structural state at call time |
| Side-effect free | Does not mutate lifecycle |
| Passive | Never initializes runtime or backends |

### `getRuntimeKernel().health()`

| Guarantee | Detail |
|-----------|--------|
| Asynchronous | Returns `Promise<RuntimeHealth>` |
| Passive | Aggregates existing backend health contracts |
| No probing | Does not execute ops or load artifacts beyond backend `health()` |
| Kernel-derived | Solely from RuntimeKernel truth sources |

### `getRuntimeKernel().executeQuery(op, params?)`

| Guarantee | Detail |
|-----------|--------|
| Authoritative execution | Routes via frozen dispatcher rules |
| Lazy init | Backends initialize on first routed execute |
| Envelope output | Returns raw contract envelope JSON string |

### `collectRuntimeTruth()`

| Guarantee | Detail |
|-----------|--------|
| Projection only | Reads `status()` + `health()` |
| Lifecycle-neutral | Never initializes runtime |
| Passive | No execute, no backend probe beyond health contract |

### `project*(...)`

| Guarantee | Detail |
|-----------|--------|
| Pure | Deterministic translators |
| No lifecycle | Never initialize, execute, or probe |

---

## Execution Chain (R-5C.10)

**Before R-5C (retired):**

```
facade → queryEngine → getRuntimeTransport → getEngine → WasmMobileTransport
  → resolveEngineQuery → RuntimeKernel
```

**After R-5C:**

```
facade → RuntimeContractClient → RuntimeKernel.executeQuery()
```

Observation path unchanged:

```
collectRuntimeTruth() → RuntimeKernel.status() + health() → projections
```

---

## Application SDK Boundary

`RuntimeContractClient` (`@/engine/runtimeContractClient`) is **not** Runtime 1.0 ABI.

It owns envelope parsing, validation, offline guards, and UAEC adaptation for UI consumption.

It calls `getRuntimeKernel().executeQuery()` — it does not own lifecycle, routing, or truth.

---

## Stability Tiers (R-5C.9)

| Tier | Scope | Exported via `public.ts` |
|------|-------|--------------------------|
| 1 | Public ABI | Yes |
| 2 | Runtime internals | No |
| 3 | Private substrate | No |
| 4 | Test harness | No (`resetRuntimeKernelForTests`, `RuntimeKernelCore`) |

---

## Verification

- `tests/test_runtime_abi_semantics.ts` — semantic contract tests
- `tests/test_runtime_import_boundaries.ts` — static import boundary enforcement
- `tests/test_runtime_observation_certification.ts` — observation freeze (R-4D)
- `tests/test_runtime_kernel.ts` — execution lifecycle (R-3E)
