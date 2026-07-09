# Phase R-4A — Runtime Observability Audit

**Mode:** Read-only · Audit · No code changes  
**Date:** 2026-07-08  
**Authority:** Phase 5F / Phase 5G (frozen) · R-2B1 Provenance (frozen) · R-3 Runtime Freeze Certification (frozen)

---

## Executive Summary

R-3 consolidated **execution ownership** into `RuntimeKernel`. R-4A finds that **observational ownership remains fragmented**.

`RuntimeKernel.status()` and `RuntimeKernel.health()` exist but have **zero production consumers**. UI, attestation, and browser health still compute parallel runtime realities through direct backend access, WASM probes, and attestation-derived projections.

**Parallel truth producers identified:** 7 (production) + 2 (dev/test)  
**Canonical kernel observation consumers:** 0 (production)  
**Migration readiness:** High — kernel API is ready; consumers are localized and replaceable without execution changes.

This document is the factual foundation for **R-4B — Runtime Truth Ownership Design**.

---

## Part 1 — Runtime Truth Inventory

| Signal | File | Purpose | Producer | Consumers |
|--------|------|---------|----------|-----------|
| `RuntimeStatus` | `runtime/kernel/RuntimeStatus.ts` | Kernel + per-backend readiness snapshot | `RuntimeKernel.status()` | **None (production)** — tests only |
| `RuntimeHealth` | `runtime/kernel/RuntimeStatus.ts` | Aggregated runtime health | `RuntimeKernel.health()` | **None (production)** — tests only |
| `RuntimeState` | `runtime/kernel/RuntimeState.ts` | Kernel lifecycle enum | `RuntimeKernel` (internal) | Via `status()` only |
| `BackendLocalState` | `runtime/backends/types.ts` | Per-backend lifecycle | `CalendarBackend`, `CosmologyBackend` | Kernel via `status()` / `health()` |
| `BackendHealth` | `runtime/backends/types.ts` | Per-backend health | Backend adapters | Kernel via `health()` |
| `oracleExecuting` | `context/RuntimeTruthProvider.tsx` | L2 oracle pass projection | Derived from `attestation.levels.oracle` | `BackendProviderRelease.engineReady` |
| `engineReady` | `context/BackendProviderRelease.tsx` | UI readiness gate projection | Maps `oracleExecuting` | `useBackend()` (no screen consumers found) |
| `engineReady` (dev) | `context/BackendProviderDev.tsx` | Dev HTTP API reachability | `facadeDev.getHealth()` HTTP probe | Dev `useBackend()` |
| `engineChecking` | `BackendProviderRelease.tsx`, `BackendProviderDev.tsx` | Loading state during truth collection | Provider local state | `useBackend()` |
| `RuntimeAttestation` | `attestation/types.ts` | L0–L3 observational evidence | `collectRuntimeAttestation()` | `RuntimeTruthProvider`, certification pipeline |
| `CertificationSnapshot` | `certification/collectCertificationSnapshot.ts` | Policy evaluation over attestation | `collectCertificationSnapshot()` | `RuntimeTruthProvider`, diagnostic panels |
| `transportHealthEnvelope()` | `runtime/syntheticHealth.ts` | Contract `health` op envelope | Static JSON builder | Kernel `executeQuery("health")` |
| `HealthResponse` | `engine/types.ts` | Engine Contract health shape | Multiple (see Part 5) | `getHealth()`, transport, UAEC |
| `getUaecBrowserHealth()` | `engine/uaecHealth.ts` | UAEC static-web health | Direct artifact + WASM load | `wasmMobileRuntime` (UAEC browser shell) |
| `ArtifactPolicyState` | `engine/policy/artifactPolicy.ts` | Artifact integrity issues | `artifactPolicy` module | Attestation L0, UAEC health, identity report |
| `RuntimeIdentityReport` | `platform/runtimeIdentity.ts` | Bundle diagnostics (not runtime state) | `collectRuntimeIdentityReport()` | `RuntimeIdentityScreen` |
| `isCosmologyRuntimeReady()` | `wasm/pyodide_bridge/runtime.ts` | Pyodide singleton ready flag | Pyodide bridge substrate | `CosmologyBackend` (internal sync) |
| `cosmologyReady` | `engine/pyodide_web/runtime.web.ts` | Unused legacy web Pyodide flag | `pyodide_web` (orphan) | **None** — not imported in active chain |
| `isOfflineRuntime()` | `config/runtimeMode.ts` | Build-time runtime mode | Config | Guards, endpoints — not readiness |
| `banner` / `summaryLine` | `RuntimeTruthProvider.tsx` | Attestation-driven UI labels | `bannerFromAttestation()`, `attestationSummaryLine()` | `RuntimeTruthBanner` |

---

## Part 2 — Runtime Producer Audit

| Producer | Produces | Source of Truth | Category |
|----------|----------|-----------------|----------|
| `RuntimeKernel.status()` | Kernel state + backend snapshots | Self (lifecycle coordinator) | **RuntimeKernel** |
| `RuntimeKernel.health()` | Aggregated `ok`/`degraded`/`failed` | Backend `.health()` + kernel state | **RuntimeKernel** |
| `RuntimeKernel.executeQuery()` | Side effect: lazy init, state → `ready` | Self | **RuntimeKernel** (execution, not observation UI) |
| `CalendarBackend.health()` | WASM load + exports check | `cachedInstance` | **Backend** (E — internal; consumed by kernel) |
| `CalendarBackend.status()` | `BackendLocalState` | `localState` / cache | **Backend** (E) |
| `CosmologyBackend.health()` | Pyodide ready check | `isCosmologyRuntimeReady()` | **Backend** (E) |
| `CosmologyBackend.status()` | `BackendLocalState` | `localState` + Pyodide sync | **Backend** (E) |
| `collectRuntimeAttestation()` | L0 artifact, L1 runtime, L2 oracle, L3 capabilities | Direct `loadWasmEngine` + `callWasmEngine` | **Observability — Parallel Truth (C)** |
| `getUaecBrowserHealth()` | UAEC-specific `HealthResponse` | Direct `resolveEngineArtifacts` + `loadWasmEngine` | **Observability — Parallel Truth (C)** |
| `transportHealthEnvelope()` | Static contract health JSON | Compile-time version constants | **Observability — Canonical via kernel execute** |
| `RuntimeTruthProvider` | `oracleExecuting`, banner, summary | Attestation snapshot | **UI — Parallel Truth (C)** |
| `BackendProviderRelease` | `engineReady` | `oracleExecuting` projection | **UI — Parallel Truth (C)** |
| `BackendProviderDev` | `engineReady` | HTTP `getHealth()` to FastAPI | **Legacy — Dev alternate chain** |
| `collectCertificationSnapshot()` | Certification status per target | Attestation input | **Observability — Parallel Truth (C)** |
| `aevaraCertificationConsumer` | Certified / not certified labels | Policy over attestation | **Observability — Observer of attestation (C chain)** |
| `collectRuntimeIdentityReport()` | Bundle SHA / symbol checks | Manifest + policy warnings | **Observability — Artifact/bundle (adjacent)** |
| `artifactPolicy` | Policy issues | Artifact validation | **Observability — Provenance (adjacent, frozen R-2B1)** |
| `wasmLoader` | Delegates load/call | `calendarBackend` | **Compatibility (D)** |
| `resolveEngineArtifacts()` | Artifact cache population | UAEC resolution | **Backend implementation + observability probe** |
| `pyodide_bridge/runtime.ts` | Pyodide singleton | `pyodidePromise` | **Backend internal (E)** |

### Competing owners summary

| Domain | Certified owner (R-3) | Parallel producers still active |
|--------|----------------------|--------------------------------|
| Lifecycle / readiness | `RuntimeKernel` | Attestation L1, UAEC health, `oracleExecuting` |
| Health | `RuntimeKernel.health()` | Attestation, UAEC health, contract `getHealth()`, backend probes |
| Capability | Attestation L3 (independent probes) | Not kernel-backed |
| Oracle executing | Should be kernel `status` | Attestation L2 via `callWasmEngine` |

---

## Part 3 — Runtime Consumer Audit

| Consumer | Reads | From | Kernel involved? | Notes |
|----------|-------|------|------------------|-------|
| `RuntimeTruthProvider` | Attestation + certification snapshot | `collectCertificationSnapshot()` → attestation | **No** | Top-level UI truth binding |
| `BackendProviderRelease` | `oracleExecuting`, `loading` | `RuntimeTruthProvider` | **No** | Maps to `engineReady` |
| `BackendProviderDev` | HTTP health status | `facadeDev.getHealth()` | **No** | Dev-only alternate chain |
| `RuntimeTruthBanner` | `banner`, `summaryLine`, `loading` | `RuntimeTruthProvider` | **No** | Attestation-driven |
| `RuntimeAttestationPanel` | Full `RuntimeAttestation` | `useRuntimeTruth()` | **No** | Labels claim "single source of truth" — **incorrect post-R-3** |
| `CertificationSnapshotPanel` | `CertificationSnapshot` | `useAevaraCertification()` | **No** | Policy over attestation |
| `RuntimeGatePreviewPanel` | Gate previews | Certification snapshot | **No** | Simulation only |
| `RuntimeIdentityScreen` | Identity report + triggers artifact resolve | `runtimeIdentity`, `resolveEngineArtifacts` | **No** | Bundle diagnostics |
| `ArtifactPolicyPanel` | Artifact policy issues | `useArtifactPolicy()` | **No** | Provenance, not runtime lifecycle |
| `useBackend()` | `engineReady`, `engineChecking` | Release or Dev provider | **No** | **No screen-level consumers found** — context exists at app root |
| `facade.getHealth()` | Contract health result | `queryEngine("health")` | **Indirect** — goes through kernel `executeQuery` unless UAEC bypass |
| `wasmMobileRuntime.getHealth()` | `HealthResponse` | UAEC bypass OR `transport.query("health")` | **Partial** — UAEC path bypasses kernel |
| `CalendarScreen`, `ObservatoryScreen` | Calendar/cosmology data | `facade` → `queryEngine` | Execute only | No direct readiness reads |
| `engineTransport.resolveEngineQuery` | Raw envelope | `getRuntimeKernel().executeQuery()` | **Yes** | Execution path only |
| `test_runtime_kernel.ts` | `status()`, `health()` | Injected kernel | **Yes** | Test-only consumer |

**Critical finding:** No production module calls `getRuntimeKernel().status()` or `.health()`.

---

## Part 4 — Direct Backend Access Audit

| Caller | Direct dependency | Intended purpose | Production? | Classification |
|--------|-------------------|------------------|-------------|----------------|
| `runtimeAttestation.ts` | `resolveEngineArtifacts`, `loadWasmEngine`, `callWasmEngine` | L0–L3 attestation collection | **Yes** | **Observability bypass (C)** |
| `uaecHealth.ts` | `resolveEngineArtifacts`, `loadWasmEngine` | UAEC browser health | **Yes** (UAEC web only) | **Observability bypass (C)** |
| `wasmMobileRuntime.ts` | `getUaecBrowserHealth()` | UAEC `health` op shortcut | **Yes** (UAEC web only) | **Observability bypass (C)** |
| `RuntimeIdentityScreen.tsx` | `resolveEngineArtifacts()` | Side-effect artifact load for diagnostics | **Yes** (diagnostics screen) | **Observability probe** |
| `calendarBackend.ts` | `resolveEngineArtifacts`, `instantiateWasmEngine` | WASM init + execute | **Yes** | **Backend implementation (E)** — kernel-coordinated |
| `cosmologyBackend.ts` | `getPyodideRuntime`, `queryCosmologyEnvelope` | Pyodide init + execute | **Yes** | **Backend implementation (E)** — kernel-coordinated |
| `wasmLoader.ts` | `calendarLoadWasmEngine`, `calendarCallWasmEngine` | Compatibility shim | **Yes** (via attestation/uaec) | **Compatibility shim (D)** |
| `wasmEngine.ts` | `callWasmEngine` | Thin bridge | **Orphan** — no callers | **Legacy (D)** |
| `wasmTransportCore.ts` | `callWasmEngine` | Test transport | **Test only** | **Test infrastructure** |
| `getAevaraState.ts` | `resolveEngineArtifacts`, cache | UAEC state read | **Yes** | **Artifact access** — not runtime readiness |
| `test_runtime_attestation.ts` | `instantiateWasmEngine`, `executeWasmQuery` | Node attestation parity test | **Test only** | **Test infrastructure** |
| `runtimeAttestation.probeOp` | `callWasmEngine` for **all** ops incl. `cosmology.live`, `health` | Capability probes | **Yes** | **Semantic mismatch** — cosmology/health probed via calendar WASM wire |

### Kernel bypass map (observability only)

```
                    ┌─────────────────────────────────────┐
                    │         RuntimeKernel               │
                    │  status() / health() — UNUSED by UI │
                    └─────────────────────────────────────┘
                                      ▲
                    executeQuery only │ (engineTransport)
                                      │
    ┌─────────────────────────────────┼─────────────────────────────────┐
    │                                 │                                 │
    ▼                                 ▼                                 ▼
runtimeAttestation              uaecHealth                    wasmMobileRuntime
    │                                 │                         (UAEC branch)
    ▼                                 ▼                                 ▼
wasmLoader ──────────────► calendarBackend ◄────────────── (same shim path)
```

---

## Part 5 — Health Semantics Audit

| Health Source | Scope | Consumers | Semantic Meaning |
|---------------|-------|-----------|------------------|
| `RuntimeKernel.health()` | Kernel + both backends | **Tests only** | Aggregated runtime: `ok`/`degraded`/`failed` from kernel state + backend health |
| `CalendarBackend.health()` | WASM instance | Kernel (internal) | WASM loaded + exports complete |
| `CosmologyBackend.health()` | Pyodide runtime | Kernel (internal) | Pyodide initialized |
| `transportHealthEnvelope()` | Synthetic contract health | Kernel on `health` route | Static OK envelope with version metadata — **no probe** |
| `queryEngine("health")` → kernel | Contract `HealthResponse` (parsed) | `facade.getHealth()`, `wasmMobileRuntime.getHealth()` (non-UAEC) | Contract-shaped health via synthetic envelope |
| `getUaecBrowserHealth()` | UAEC `HealthResponse` | `wasmMobileRuntime` UAEC branch | Artifact resolved + WASM loaded + policy mode — **different shape and semantics** |
| `runtimeAttestation` L0 | Artifact policy | Attestation UI, certification | UAEC contract satisfied |
| `runtimeAttestation` L1 | WASM instantiate | Attestation UI, certification | WASM exports available — **parallel to calendar backend health** |
| `runtimeAttestation` L2/L3 | Oracle + capabilities | Attestation UI, `oracleExecuting` | `calendar.now` probe + tier A/B via WASM wire |
| `facadeDev.getHealth()` | HTTP FastAPI health | `BackendProviderDev` | Dev server reachability — **unrelated to production runtime** |
| `artifactPolicy` issues | Artifact integrity | Identity report, attestation L0 | Provenance — not runtime health |

### Multiple meanings of "healthy" — confirmed

At least **five distinct health models** coexist:

1. **Kernel health** — aggregated operational status (unused by UI)
2. **Contract health** — synthetic envelope / parsed `HealthResponse`
3. **UAEC browser health** — WASM load + artifact policy mode
4. **Attestation levels** — L0/L1/L2 pass/fail ladder
5. **Dev HTTP health** — FastAPI reachability

They are **not equivalent** and can disagree (e.g., kernel `ready` while attestation L2 `fail` if probes diverge).

---

## Part 6 — Readiness Audit

| Readiness Signal | Meaning | Producer | Consumers |
|------------------|---------|----------|-----------|
| `RuntimeKernel` state `ready` | Kernel operational (lazy or eager init) | `RuntimeKernel` | **None (UI)** |
| `RuntimeKernel` state `initializing` | Eager init in progress | `RuntimeKernel` | **None (UI)** |
| `RuntimeKernel` state `failed` | Eager init failed | `RuntimeKernel` | **None (UI)** |
| `RuntimeKernel` state `shutdown` | Kernel shut down | `RuntimeKernel` | **None (UI)** |
| `BackendLocalState` `ready` | Backend initialized | Backend adapters | Kernel `status()` only |
| `oracleExecuting` | Attestation L2 oracle `pass` | `RuntimeTruthProvider` | `BackendProviderRelease.engineReady` |
| `engineReady` (release) | Alias for `oracleExecuting` | `BackendProviderRelease` | `useBackend()` |
| `engineReady` (dev) | HTTP health `status === "ok"` | `BackendProviderDev` | Dev `useBackend()` |
| `engineChecking` | Snapshot collection in flight | Providers | `useBackend()` |
| `isCosmologyRuntimeReady()` | Pyodide singleton loaded | `pyodide_bridge` | `CosmologyBackend` internal |
| WASM `cachedInstance` presence | Calendar loaded | `calendarBackend` | Backend health/status |
| `truth.loading` | Attestation refresh active | `RuntimeTruthProvider` | Banner, panels |

### Multiple readiness models — confirmed

UI readiness (`engineReady`) is **attestation-derived**, not **kernel-derived**. Kernel can be `ready` via lazy execute without ever feeding UI.

---

## Part 7 — Capability Audit

| Capability | Producer | Consumer | RuntimeKernel involved? |
|------------|----------|----------|-------------------------|
| C-A: `calendar.now`, `calendar.ast` | `runtimeAttestation` via `callWasmEngine` | Attestation panel, certification | **No** — direct WASM |
| C-B: `health`, `cosmology.live` | `runtimeAttestation` via `callWasmEngine` | Attestation panel, certification | **No** — **incorrect routing** (WASM wire, not dispatcher) |
| L2 Oracle probe (`calendar.now`) | `runtimeAttestation` | `oracleExecuting` | **No** |
| Certification per-target status | `aevaraCertificationConsumer` over attestation | Gate/snapshot panels | **No** |
| UAEC WASM load proof | `uaecHealth` | `wasmMobileRuntime` health | **No** |
| Runtime gate preview | `aevaraRuntimeGate` over certification | `RuntimeGatePreviewPanel` | **No** |
| Bundle symbol/SHA checks | `runtimeIdentity` | `RuntimeIdentityScreen` | **No** |
| Kernel `executeQuery` capability | `RuntimeKernel` | All contract ops via transport | **Yes** — execution, not surfaced as capability matrix |

---

## Part 8 — Runtime Observation Dependency Graph

### Current state (with bypasses highlighted)

```mermaid
flowchart TB
  subgraph ui [UI Layer]
    BPR[BackendProviderRelease]
    RTP[RuntimeTruthProvider]
    RTB[RuntimeTruthBanner]
    RAP[RuntimeAttestationPanel]
    CSP[CertificationSnapshotPanel]
    RGP[RuntimeGatePreviewPanel]
    RIS[RuntimeIdentityScreen]
  end

  subgraph obs [Observability - Parallel Truth]
    CCS[collectCertificationSnapshot]
    CRA[collectRuntimeAttestation]
    UAEC[uaecHealth]
    RID[collectRuntimeIdentityReport]
    AP[artifactPolicy]
  end

  subgraph compat [Compatibility]
    WL[wasmLoader]
    ET[engineTransport.resolveEngineQuery]
  end

  subgraph frozen [Frozen Runtime Core]
    RK[RuntimeKernel]
    DISP[Dispatcher]
    REG[BackendRegistry]
    CB[CalendarBackend]
    COB[CosmologyBackend]
  end

  BPR -->|oracleExecuting| RTP
  RTB --> RTP
  RAP --> RTP
  CSP --> RTP
  RGP --> RTP
  RTP --> CCS
  CCS --> CRA

  CRA -->|loadWasmEngine callWasmEngine| WL
  UAEC -->|loadWasmEngine| WL
  WL --> CB

  RIS --> AP
  RIS --> RID
  CRA --> AP

  ET -->|executeQuery only| RK
  RK --> DISP --> REG
  REG --> CB
  REG --> COB

  WMR[wasmMobileRuntime] -->|UAEC health branch| UAEC
  WMR -->|other ops| ET

  RK -.->|status health UNUSED| NOWHERE[No UI consumer]
```

### Target state (R-4 end state — design reference only)

```
UI → RuntimeTruthProvider → RuntimeKernel.status() / health()
                          → runtimeAttestation (auditor, optional capability probes via kernel)
```

---

## Part 9 — Ownership Classification

| Component | Class | Rationale |
|-----------|-------|-----------|
| `RuntimeKernel.status()` / `health()` | **A — Canonical** | Defined as sole lifecycle/readiness authority in R-3; not yet consumed |
| `RuntimeKernel.executeQuery()` | **A — Canonical** | Production execute path |
| `Dispatcher` / `routes.ts` | **A — Canonical** | Frozen routing |
| `BackendRegistry` | **A — Canonical** | Frozen identity |
| `CalendarBackend` / `CosmologyBackend` execute | **E — Backend Internal** | Implementation-private; kernel-coordinated |
| Backend `.health()` / `.status()` | **E — Backend Internal** | Consumed only by kernel |
| `transportHealthEnvelope` via kernel | **A — Canonical** | Synthetic health route |
| `facade` / `queryEngine` execute path | **D — Compatibility** | Delegates to kernel for ops |
| `wasmLoader` | **D — Compatibility** | Shim to calendarBackend |
| `runtimeAttestation` | **C — Parallel Truth** | Independent probes via WASM |
| `getUaecBrowserHealth` | **C — Parallel Truth** | Independent WASM load check |
| `RuntimeTruthProvider` | **C — Parallel Truth** | Projects attestation, not kernel |
| `oracleExecuting` | **C — Parallel Truth** | Attestation L2, not kernel state |
| `BackendProviderRelease.engineReady` | **C — Parallel Truth** | Maps `oracleExecuting` |
| `collectCertificationSnapshot` | **C — Parallel Truth** | Built on attestation |
| Certification consumer / gate | **C — Parallel Truth** | Observer of attestation chain |
| `BackendProviderDev` | **Legacy** | Dev HTTP chain — out of production freeze |
| `artifactPolicy` | **Adjacent** | Provenance (frozen R-2B1) — not runtime lifecycle |
| `runtimeIdentity` | **Adjacent** | Bundle diagnostics |
| `pyodide_web/runtime.web.ts` | **Legacy** | Unused orphan |
| `wasmEngine.resolveWasmEngine` | **Legacy** | No callers |
| `wasmTransportCore` | **Test-only** | |

---

## Part 10 — Migration Readiness

| Component | Replaceable? | Depends on kernel already? | Future phase | Notes |
|-----------|--------------|---------------------------|--------------|-------|
| `RuntimeTruthProvider` | **Yes** | No | **R-4C** | Central migration target |
| `oracleExecuting` | **Yes** | No | **R-4C** | Map to `status().state === "ready"` (+ optional health) |
| `BackendProviderRelease.engineReady` | **Yes** | No | **R-4C** | Consume kernel via truth provider |
| `runtimeAttestation` | **Yes** | No | **R-4C** | L0/L1 from kernel health; L2/L3 optional kernel execute probes |
| `getUaecBrowserHealth` | **Yes** | No | **R-4C** | Delegate to `RuntimeKernel.health()` |
| `wasmMobileRuntime` UAEC branch | **Yes** | Partial (non-UAEC uses kernel) | **R-4C** | Remove bypass |
| `RuntimeAttestationPanel` labels | **Yes** | No | **R-4C** | Update "single source of truth" copy |
| `collectCertificationSnapshot` | **Partial** | No | **R-4C** | Re-root attestation input on kernel evidence |
| `CertificationSnapshotPanel` | **Yes** | No | **R-4C** | Consumer migration |
| `RuntimeGatePreviewPanel` | **Yes** | No | **R-4C** | Indirect via certification |
| `BackendProviderDev` | **No** (dev chain) | N/A | Out of scope | Dev HTTP is intentionally separate |
| `artifactPolicy` | **No** | N/A | Frozen | Provenance layer |
| `runtimeIdentity` | **Partial** | No | R-4 or later | Bundle diagnostics — may stay artifact-focused |
| `wasmLoader` shim | **Deferred** | Delegates to backend | **R-5** | Retire after attestation migration |
| `facade` / `queryEngine` | **Deferred** | Execute via kernel | **R-5** | Wrapper retirement |
| Kernel `health()`/`status()` exposure | **Ready** | N/A | **R-4B** | API exists; needs UI contract mapping |

### Migration blockers

**None architectural.** R-3 freeze is intact. R-4 is consumer rewiring only.

### Migration risks (for R-4B planning)

1. **Semantic alignment** — Attestation L0/L1/L2 must map to kernel/backend health without changing pass/fail meaning for certification policy.
2. **UAEC health shape** — `HealthResponse` contract vs `RuntimeHealth` type requires a projection layer.
3. **Tier-B probes** — Today routed incorrectly through WASM; migration should use `kernel.executeQuery()` for correct routing semantics.
4. **`oracleExecuting` meaning shift** — From "L2 oracle probe pass" to "kernel ready" may change UI behavior; needs explicit mapping decision in R-4B.

---

## Success Criteria

| Criterion | Requirement | Status |
|-----------|-------------|--------|
| Every runtime producer identified | ✓ | ✓ Part 2 |
| Every runtime consumer identified | ✓ | ✓ Part 3 |
| Every direct backend bypass documented | ✓ | ✓ Part 4 |
| Every health definition documented | ✓ | ✓ Part 5 |
| Every readiness definition documented | ✓ | ✓ Part 6 |
| Every capability probe documented | ✓ | ✓ Part 7 |
| Parallel runtime truths classified | ✓ | ✓ Part 9 |
| Migration readiness established | ✓ | ✓ Part 10 |

---

## Freeze Statement

**R-4A establishes the complete observational map of the Orae Aevara Runtime.**

No behavior changes occurred in this phase.

### Key conclusion for R-4B

> **Execution truth is unified (R-3). Observation truth is not (R-4A finding).**

`RuntimeKernel` is the certified producer of `status()` and `health()`, but the application still observes runtime through **attestation probes**, **UAEC health**, and **`oracleExecuting`** — none of which consult the kernel today.

R-4B must map every UI-facing observable to `RuntimeKernel.status()` or `RuntimeKernel.health()` (with explicit projection rules where contract shapes differ), without modifying frozen execution behavior.

---

*Audit performed read-only against repository state post-R-3F freeze certification.*
