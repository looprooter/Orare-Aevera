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
# Phase R-4B â€” Runtime Truth Ownership Design

**Mode:** Architecture design only Â· No implementation Â· No refactoring Â· No code changes  
**Date:** 2026-07-08  
**Authority:** Phase 5F / Phase 5G (frozen) Â· R-2B1 Provenance (frozen) Â· R-3 Runtime Freeze Certification (frozen) Â· R-4A Runtime Observability Audit (frozen)

**Status:** **Frozen architectural contract** for Runtime Observation ownership.

---

## Executive Summary

| Phase | Question answered |
|-------|-------------------|
| R-3B | Who executes? |
| **R-4B** | **Who is allowed to say what execution means?** |

R-3 certified that `RuntimeKernel` is the sole execution authority. R-4B certifies that `RuntimeKernel.status()` and `RuntimeKernel.health()` are the **sole canonical producers of runtime observation**.

Everything else is a **projection** (Type B), **presentation** (Type C), or **compatibility shim** (Type D). Nothing above the kernel may compute runtime reality.

**No code changes occur in R-4B.** This document is the mandate for **R-4C â€” Runtime Truth Consumer Migration**.

---

## Certified Principles

### P1 â€” Runtime Produces Truth

`RuntimeKernel` is the only canonical producer of runtime state and operational condition.

### P2 â€” Observers Never Execute

Observers may never:

- initialize runtime
- execute runtime operations for observation
- probe backends directly
- infer runtime state from implementation caches, singletons, or artifact side effects

Observers consume `RuntimeKernel.status()` and `RuntimeKernel.health()` only.

### P3 â€” Projection Is Allowed

Different consumers may translate runtime truth into different vocabularies (contract envelopes, attestation levels, UI booleans). Projection is permitted. Parallel truth is not.

### P4 â€” Runtime Does Not Present

`RuntimeKernel` owns execution truth. It does not own UI, certification badges, browser wording, release presentation, or policy evaluation.

### P5 â€” Information Flows Downstream

```
RuntimeKernel â†’ Projection â†’ Presentation
```

Never the reverse. No observer may feed truth back into the kernel observation model.

---

## Part 1 â€” Runtime Truth Charter

### `RuntimeKernel` as single observation authority

**Responsibilities (frozen):**

| Responsibility | API |
|----------------|-----|
| Structural runtime truth | `status(): RuntimeStatus` |
| Operational runtime truth | `health(): Promise<RuntimeHealth>` |
| Execution (R-3, unchanged) | `executeQuery()`, `initialize()`, `shutdown()`, `reset()` |

**Guarantees:**

1. `status()` is synchronous and reflects the kernel lifecycle coordinator's current view.
2. `health()` aggregates kernel state with per-backend health obtained through the registry â€” not by bypassing the kernel.
3. Backend lifecycle state visible to observers is always mediated by the kernel (via `status().backends` and `health().backends`).
4. Lazy initialization side effects during execution may update kernel state; observers read the result via `status()` / `health()`, never by inspecting caches.

**Non-responsibilities (explicitly outside Runtime):**

| Domain | Owner |
|--------|-------|
| Artifact / release provenance | `artifactPolicy` + R-2B1 build pipeline |
| Certification policy evaluation | `aevaraCertificationPolicy` |
| UI presentation | React components / providers |
| Browser shell compatibility wording | UAEC projection layer |
| Dev-mode HTTP reference transport | `devTransport` / `BackendProviderDev` |
| Bundle identity diagnostics | `runtimeIdentity` |
| Engine Contract envelope shape | Frozen contract layer |
| Scientific computation | Calendar / Cosmology backends (execution only) |

---

## Part 2 â€” Runtime Truth Model

### Two canonical observations

Runtime exposes **exactly two** canonical observation APIs. Together they form the **Runtime Truth Model**.

```
                 RuntimeKernel
          status()      health()
               â”‚            â”‚
        Structural      Operational
           truth           truth
```

### `RuntimeStatus` â€” Structural truth (state)

**Answers:** *What is the runtime's lifecycle position?*

| Field | Type (frozen R-3E) | Meaning |
|-------|---------------------|---------|
| `state` | `RuntimeState` | Kernel lifecycle: `uninitialized` \| `initializing` \| `ready` \| `failed` \| `shutdown` |
| `initializedAt` | `number?` | Epoch ms when eager `initialize()` succeeded; absent under lazy-only readiness |
| `lastError` | `string?` | Last kernel-level init failure message |
| `backends.calendar` | `BackendStatusSnapshot` | Calendar structural state: `{ id, state: BackendLocalState }` |
| `backends.cosmology` | `BackendStatusSnapshot` | Cosmology structural state: `{ id, state: BackendLocalState }` |

`BackendLocalState`: `uninitialized` \| `initializing` \| `ready` \| `failed`

**Structural questions owned here:**

- Is the runtime initialized (eager path)?
- Is the runtime ready to accept coordination?
- Is the runtime failed or shut down?
- Which backends are initialized / ready / failed?
- What was the last runtime-level error?

**`status()` is state, not condition.** It describes position in the lifecycle graph, not whether execution would succeed right now.

### `RuntimeHealth` â€” Operational truth (condition)

**Answers:** *Can the runtime execute, and in what quality?*

| Field | Type (frozen R-3E) | Meaning |
|-------|---------------------|---------|
| `status` | `RuntimeHealthStatus` | Aggregated: `ok` \| `degraded` \| `failed` |
| `state` | `RuntimeState` | Kernel state at time of health read (denormalized for observer convenience) |
| `detail` | `string?` | Human-readable aggregate degradation/failure reason |
| `backends.calendar` | `BackendHealth` | `{ status: ok\|degraded\|failed, detail? }` |
| `backends.cosmology` | `BackendHealth` | `{ status: ok\|degraded\|failed, detail? }` |

**Operational questions owned here:**

- Can the runtime execute calendar operations?
- Can the runtime execute cosmology operations?
- Is the runtime partially operational (degraded)?
- Is the runtime failed?

**`health()` is condition, not presentation.** It does not produce UI labels, contract envelopes, or certification verdicts.

### Relationship between `RuntimeStatus` and `RuntimeHealth`

| Dimension | `RuntimeStatus` | `RuntimeHealth` |
|-----------|-----------------|-----------------|
| Nature | Structural / lifecycle | Operational / capability |
| Sync | Synchronous | Async (may await backend health) |
| Primary use | Readiness projections | Health projections, degradation |
| `ready` kernel + uninitialized cosmology | `state: ready`, cosmology `uninitialized` | Likely `degraded` (cosmology not loaded) |
| `failed` kernel | `state: failed` | `failed` |
| `shutdown` kernel | `state: shutdown` | `failed` |

**Rule:** Observers that need both lifecycle position and operational quality read **both** APIs. Neither subsumes the other.

**Rule:** Observers must not reconstruct `RuntimeHealth` from `RuntimeStatus` alone or vice versa. The kernel owns aggregation logic.

---

## Part 3 â€” Projection Model

### Definition

A **projection** transforms canonical runtime truth into a specialized vocabulary **without creating new runtime facts**.

```
RuntimeKernel.status()  â”€â”€â”
                          â”œâ”€â”€â–º Projection function â”€â”€â–º Specialized view
RuntimeKernel.health()  â”€â”€â”˜
```

**Projection pipeline (frozen):**

```
Layer 0 â€” Canonical     RuntimeKernel.status() / health()
Layer 1 â€” Projection    TruthProvider, Attestation, UAEC, Contract health
Layer 2 â€” Presentation  Banners, badges, panels, labels
Layer 3 â€” Compatibility Wrappers (R-5 retirement)
```

**Projection invariants:**

1. Projections are **pure functions of runtime truth** (+ frozen adjacent inputs where explicitly allowed).
2. Projections may **not** write runtime state, initialize backends, or execute operations.
3. Projections may **cache** results for UI performance; cache invalidation is refresh-driven, not cache-inference-driven.
4. If runtime truth and a projection disagree after R-4C migration, **runtime truth wins**.

### Allowed adjacent inputs (not runtime truth)

These are **not** parallel runtime producers. They are frozen adjacent domains that projections may combine with runtime truth:

| Adjacent input | Owner | Used for |
|----------------|-------|----------|
| `artifactPolicy` issues | R-2B1 provenance | Attestation L0 only |
| `hostEngineQuery` availability | Dev/CI host bridge | Attestation host_dependency |
| Certification policy rules | `aevaraCertificationPolicy` | Certification evaluation |
| Dev HTTP health | `devTransport` | Dev provider only |

---

## Part 4 â€” Observer Classification

| Component | Reads (future) | Produces | Type | Notes |
|-----------|----------------|----------|------|-------|
| `RuntimeKernel.status()` | Internal coordinator + registry | `RuntimeStatus` | **A â€” Canonical** | Sole structural producer |
| `RuntimeKernel.health()` | Registry backend health + kernel state | `RuntimeHealth` | **A â€” Canonical** | Sole operational producer |
| `RuntimeTruthProvider` | `status()`, `health()`, attestation projection, certification | UI truth state | **B â€” Projection** | Presentation orchestrator |
| `BackendProviderRelease` | `RuntimeTruthProvider` | `engineReady`, `engineChecking` | **B â€” Projection** | No independent probes |
| `BackendProviderDev` | HTTP `getHealth()` (dev chain) | Dev `engineReady` | **D â€” Compatibility** | Out of production observation tree |
| `runtimeAttestation` | `status()`, `health()`, `artifactPolicy`, optional host | `RuntimeAttestation` | **B â€” Projection** | Evaluates; does not define |
| `uaecHealth` / UAEC branch | `health()` (+ artifact policy for diagnostics field) | `HealthResponse` | **B â€” Projection** | Browser vocabulary |
| `collectCertificationSnapshot` | Attestation projection + policy | `CertificationSnapshot` | **B â€” Projection** | Policy over projected attestation |
| `aevaraCertificationConsumer` | Certification input | Status labels | **B â€” Projection** | Pure interpretation |
| `oracleExecuting` | `status()` (+ optional `health()`) | `boolean \| null` | **B â€” Projection** | Replaces attestation L2 derivation |
| `engineReady` (release) | `oracleExecuting` or direct `status()` | `boolean \| null` | **B â€” Projection** | UI readiness |
| `transportHealthEnvelope` | Invoked only via `executeQuery("health")` | Contract JSON | **B â€” Projection** | Execution-path contract view; observation uses `health()` |
| `facade.getHealth()` | `health()` projection â†’ `HealthResponse` | Contract health | **B â€” Projection** | Replaces execute-then-parse for observation |
| `wasmMobileRuntime` UAEC branch | `uaecHealth` projection | Parsed health | **B â€” Projection** | Remove direct WASM probe |
| `RuntimeTruthBanner` | `RuntimeTruthProvider` | Banner copy | **C â€” Presentation** | Never probes |
| `RuntimeAttestationPanel` | `RuntimeTruthProvider` | Panel labels | **C â€” Presentation** | Never probes |
| `CertificationSnapshotPanel` | `useAevaraCertification` | Panel display | **C â€” Presentation** | Never probes |
| `RuntimeGatePreviewPanel` | Certification snapshot | Gate preview | **C â€” Presentation** | Never probes |
| `runtimeTruthLabels` | Attestation/certification values | Label strings | **C â€” Presentation** | Vocabulary only |
| `engineTransport.resolveEngineQuery` | `executeQuery()` | Envelope string | **D â€” Compatibility** | Execution wrapper (R-5) |
| `wasmLoader` | `calendarBackend` shim | WASM load/call | **D â€” Compatibility** | No observation after R-4C |
| `queryEngine` / `getEngine` | Transport chain | Query results | **D â€” Compatibility** | R-5 |
| `runtimeIdentity` | Artifact manifest, policy warnings | Bundle report | **Adjacent** | Not runtime lifecycle |
| `artifactPolicy` | Artifact validation | Policy issues | **Adjacent** | Provenance (R-2B1) |

---

## Part 5 â€” Health Ownership

### Canonical owner

**`RuntimeKernel.health()` is the only canonical health producer.**

All health semantics reduce to:

```
RuntimeHealth.status          â†’ aggregate
RuntimeHealth.backends.*      â†’ per-domain operational condition
```

### Projection rules (frozen for R-4C)

| Current health system | Future source | Projection rule |
|----------------------|---------------|-----------------|
| **Kernel health** | `getRuntimeKernel().health()` | Canonical â€” no projection |
| **UAEC browser health** | `RuntimeHealth` | `projectUaecHealth(health, artifactPolicy.mode)` â†’ `HealthResponse` with `runtime: "uaec-browser"`, `diagnostics.wasm` from `health.backends.calendar.status` |
| **Synthetic transport health** | `RuntimeHealth` + contract constants | `projectContractHealth(health)` â†’ same JSON shape as `transportHealthEnvelope()`; versions from frozen constants; operational fields from `health` |
| **`facade.getHealth()` / `getEngine().getHealth()`** | `RuntimeHealth` | `projectContractHealth(health)` â€” observation path does not require `executeQuery("health")` |
| **Attestation L1 (runtime)** | `RuntimeHealth` | `L1 = pass` iff `health.backends.calendar.status === "ok"` AND `health.state` not in `shutdown` |
| **Attestation L0 (artifact)** | `artifactPolicy` (adjacent) | `L0 = pass` iff no fatal artifact policy issues â€” **provenance, not runtime** |
| **Attestation L2 (oracle)** | `RuntimeHealth` + `RuntimeStatus` | `L2 = pass` iff `status.state === "ready"` AND `health.backends.calendar.status === "ok"` |
| **Attestation L3 capabilities** | `RuntimeHealth` per domain | See Part 7 |
| **Dev HTTP health** | `devTransport` HTTP | **Out of scope** â€” dev chain unchanged |

### Semantic distinctions (frozen)

| Term | Meaning | Owner |
|------|---------|-------|
| **Runtime health** | Operational condition of kernel + backends | `RuntimeKernel.health()` |
| **Transport health** | Engine Contract `health` op envelope shape | Projection of `RuntimeHealth` |
| **Browser compatibility health** | UAEC `HealthResponse` with shell-specific diagnostics | Projection of `RuntimeHealth` |
| **Certification health** | L0â€“L3 pass/fail ladder | Projection of `RuntimeHealth` + `artifactPolicy` + rules |
| **Dev server health** | FastAPI reachability | Dev transport only |

**Rule:** Multiple vocabularies are allowed. Multiple truths are not.

---

## Part 6 â€” Readiness Ownership

### Canonical owner

**`RuntimeStatus` owns readiness.**

Readiness is a **structural** concept: where the runtime sits in its lifecycle and per-backend initialization graph.

### Frozen readiness projections

| Signal | Current producer (R-4A) | Future projection rule |
|--------|-------------------------|------------------------|
| **`oracleExecuting`** | `attestation.levels.oracle === "pass"` | `status.state === "ready"` AND `health.backends.calendar.status !== "failed"` |
| **`engineReady` (release)** | `oracleExecuting` | Same as `oracleExecuting`, or alias: `status.state === "ready"` |
| **`engineChecking`** | Provider loading flag | `true` while async `health()` refresh in flight â€” **presentation timing**, not readiness truth |
| **Calendar ready** | Backend cache / attestation L1 | `status.backends.calendar.state === "ready"` |
| **Cosmology ready** | `isCosmologyRuntimeReady()` direct | `status.backends.cosmology.state === "ready"` |
| **Runtime initialized** | Implicit / attestation | `status.state` not in `uninitialized` OR `status.initializedAt` defined |
| **Runtime failed** | Scattered | `status.state === "failed"` |
| **Loading indicators** | Provider `loading` | **Type C** â€” UI state during refresh; not a readiness model |

### `engineReady` mapping (frozen)

```
engineReady = (status.state === "ready")
           && (health.status !== "failed")
```

Nullable tri-state preserved for UI:

| Value | Meaning |
|-------|---------|
| `null` | Observation not yet collected |
| `true` | Runtime structurally ready and not failed |
| `false` | Runtime not ready, failed, or shut down |

**Compatibility note for R-4C:** Pre-migration `oracleExecuting` equated to L2 oracle probe pass. Post-migration it equates to kernel readiness projection. R-4C must verify UI behavior is acceptable or provide a transitional mapping table in implementation notes â€” **architecture freezes kernel-derived meaning**.

---

## Part 7 â€” Capability Ownership

### Capability is observation, not execution

Capability answers: *Given current runtime condition, which operations could the runtime satisfy?*

**Pipeline (frozen):**

```
RuntimeKernel.health()
        â”‚
        â–¼
Capability Projection (pure rules)
        â”‚
        â–¼
RuntimeAttestation.capabilities
        â”‚
        â–¼
Certification Policy Evaluation
        â”‚
        â–¼
Presentation (panels, badges)
```

### Capability projection rules (no observer execution)

| Capability key | Projection rule |
|----------------|-----------------|
| `calendar.now` | `ok` if `health.backends.calendar.status === "ok"`; `error` if `failed`; else `unavailable` |
| `calendar.ast` | Same as `calendar.now` |
| `health` | `ok` if `health.status === "ok"`; `error` if `failed`; else `unavailable` |
| `cosmology.live` | `ok` if `health.backends.cosmology.status === "ok"`; `error` if `failed`; else `unavailable` |

**Rule:** Capability projection uses `RuntimeHealth` only. No `callWasmEngine`, no `executeQuery` from attestation collectors.

**Rule:** This replaces the R-4A anti-pattern where Tier-B capabilities were probed through calendar WASM wire.

### Certification ownership

| Layer | Owner | Input |
|-------|-------|-------|
| Capability observation | Attestation projection | `RuntimeHealth` |
| Certification verdict | `aevaraCertificationPolicy` | Projected attestation + target environment |
| Certification presentation | Consumer / panels | Certification status |

`RuntimeKernel` does **not** certify. It produces truth. Certification **evaluates** truth.

---

## Part 8 â€” Attestation Charter

### Redefinition

`runtimeAttestation` **evaluates** runtime. It **never defines** runtime.

**Before (R-4A â€” parallel truth):**

```
runtimeAttestation â†’ loadWasmEngine / callWasmEngine â†’ decides L0â€“L3
```

**After (R-4B â€” frozen):**

```
RuntimeKernel.status() + health() + artifactPolicy
        â”‚
        â–¼
Attestation projection rules
        â”‚
        â–¼
RuntimeAttestation (evidence record)
```

### Attestation level mapping (frozen)

| Level | Name | Source | Rule |
|-------|------|--------|------|
| **L0** | Artifact | `artifactPolicy` (adjacent) | Fatal policy issues â†’ `fail` |
| **L1** | Runtime | `RuntimeHealth.backends.calendar` | Calendar operational â†’ `pass` |
| **L2** | Oracle | `RuntimeStatus` + `RuntimeHealth` | Kernel `ready` + calendar ok â†’ `pass` |
| **L3** | Capabilities | `RuntimeHealth` per domain | Capability projection table |

### Attestation guarantees after R-4C

1. **Never** calls `loadWasmEngine`, `callWasmEngine`, `getPyodideRuntime`, or `resolveEngineArtifacts` for observation.
2. **Never** bypasses `RuntimeKernel` for runtime condition.
3. **May** read `artifactPolicy` for L0 (provenance adjacent input).
4. **May** read `resolveHostEngineQuery()` for `host_dependency` metadata (dev/CI adjacent).
5. Output schema `orae-runtime-attestation/v1` **unchanged** â€” projection rules change, not contract shape.

### Relationship diagram

```
RuntimeStatus â”€â”€â”€â”€â”€â”€â”
                    â”œâ”€â”€â–º runtimeAttestation â”€â”€â–º CertificationInput â”€â”€â–º Certification
RuntimeHealth â”€â”€â”€â”€â”€â”€â”¤
artifactPolicy â”€â”€â”€â”€â”€â”˜ (L0 only)
```

---

## Part 9 â€” Projection Taxonomy

### Type A â€” Canonical

**Produced only by `RuntimeKernel`.**

| API | Output |
|-----|--------|
| `status()` | `RuntimeStatus` |
| `health()` | `RuntimeHealth` |

### Type B â€” Projection

**Transforms runtime truth (Â± allowed adjacent inputs) into specialized views.**

Examples: `RuntimeTruthProvider`, `runtimeAttestation`, `uaecHealth`, `collectCertificationSnapshot`, `oracleExecuting`, `engineReady`, contract health projection.

### Type C â€” Presentation

**Pure UI. Reads projections only. Never probes runtime.**

Examples: `RuntimeTruthBanner`, `RuntimeAttestationPanel`, `runtimeTruthLabels`, loading spinners, status icons.

### Type D â€” Compatibility

**Legacy wrappers and alternate chains. Scheduled for R-5 retirement.**

Examples: `queryEngine`, `getEngine`, `resolveEngineQuery`, `engineTransport`, `wasmLoader`, `BackendProviderDev`.

---

## Part 10 â€” Observer Rules (Frozen Invariants)

Every runtime observer **must** satisfy:

| Rule | Requirement |
|------|-------------|
| **O1** | Never execute runtime operations for observation |
| **O2** | Never initialize runtime or backends for observation |
| **O3** | Never probe backends directly (`loadWasmEngine`, `callWasmEngine`, `getPyodideRuntime`, backend `.health()` outside kernel) |
| **O4** | Never infer readiness from implementation caches, singletons, or artifact resolution side effects |
| **O5** | Observe `RuntimeKernel.status()` and/or `health()` as the sole runtime truth source |
| **O6** | Never write kernel or backend lifecycle state |
| **O7** | Information flows downstream only â€” observers do not define truth consumed by the kernel |

These join the R-3 frozen invariants as **permanent observation invariants**.

---

## Part 11 â€” Ownership Matrix

| Responsibility | Runtime owner (canonical) | Projection owner |
|----------------|---------------------------|-------------------|
| **Execution** | `RuntimeKernel.executeQuery()` | `engineTransport` (D, R-5) |
| **Lifecycle state** | `RuntimeStatus.state` | â€” |
| **Backend structural state** | `RuntimeStatus.backends.*` | â€” |
| **Operational health** | `RuntimeHealth` | â€” |
| **Aggregate degraded/failed** | `RuntimeHealth.status` | â€” |
| **UI readiness (`engineReady`)** | â€” | `BackendProviderRelease` â† `RuntimeTruthProvider` |
| **Oracle executing flag** | â€” | `RuntimeTruthProvider` â† `status()` + `health()` |
| **Attestation L0** | â€” | `runtimeAttestation` â† `artifactPolicy` |
| **Attestation L1â€“L3** | â€” | `runtimeAttestation` â† `health()` / `status()` |
| **Capability matrix** | â€” | `runtimeAttestation` â† `health()` rules |
| **Certification verdict** | â€” | `aevaraCertificationPolicy` â† projected attestation |
| **UAEC `HealthResponse`** | â€” | `uaecHealth` â† `health()` |
| **Contract `HealthResponse`** | â€” | Contract health projection â† `health()` |
| **UI banners / labels** | â€” | Presentation components |
| **Artifact integrity** | â€” | `artifactPolicy` (R-2B1, adjacent) |
| **Bundle identity report** | â€” | `runtimeIdentity` (adjacent) |
| **Dev server reachability** | â€” | `BackendProviderDev` (D, dev only) |

---

## Part 12 â€” Observation Dependency Graph

### Frozen architecture (post-R-4C target)

```
                         RuntimeKernel
                    status()     health()
                         â”‚           â”‚
                         â””â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”˜
                               â”‚
                    Runtime Truth Model
                               â”‚
         â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
         â”‚                     â”‚                     â”‚
         â–¼                     â–¼                     â–¼
 RuntimeTruthProvider   runtimeAttestation    uaecHealth
   (orchestrator)         (evaluator)         (browser vocab)
         â”‚                     â”‚                     â”‚
         â”‚                     â–¼                     â”‚
         â”‚            collectCertificationSnapshot   â”‚
         â”‚                     â”‚                     â”‚
         â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¼â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
                               â”‚
                               â–¼
                    BackendProviderRelease
                               â”‚
                               â–¼
              Presentation (banners, panels, badges)
                               â”‚
                               â–¼
                              UI
```

### Adjacent inputs (dashed â€” not runtime truth)

```
artifactPolicy â”€â”€â”€â”€â”€â”€â”€â”€â”€â–º runtimeAttestation (L0 only)
hostEngineQuery â”€â”€â”€â”€â”€â”€â”€â”€â–º runtimeAttestation (host_dependency metadata)
aevaraCertificationPolicy â–º certification consumer
```

### One-way flow (frozen)

```
âœ“  RuntimeKernel â†’ Projection â†’ Presentation
âœ—  Attestation â†’ Runtime
âœ—  UAEC â†’ WASM load â†’ infer readiness
âœ—  UI â†’ backend probe â†’ infer health
```

### Dev chain (outside production observation tree)

```
BackendProviderDev â†’ HTTP FastAPI health
(devTransport â€” not kernel-projected)
```

---

## Projection Mapping Table (R-4C mandate)

| Component | Future source | Migration type |
|-----------|---------------|----------------|
| `RuntimeTruthProvider` | `status()` + `health()` + projected attestation | Rewire read path |
| `BackendProviderRelease` | `RuntimeTruthProvider` only | Remove `oracleExecuting` attestation chain |
| `runtimeAttestation` | `status()` + `health()` + `artifactPolicy` | Replace probes with rules |
| `uaecHealth` | `health()` projection | Remove `loadWasmEngine` |
| `wasmMobileRuntime` UAEC branch | `uaecHealth` projection | Remove bypass |
| `collectCertificationSnapshot` | Projected attestation | Input chain only |
| `oracleExecuting` | `status()` + `health()` | Rule replacement |
| `engineReady` | `status()` + `health()` | Rule replacement |
| `facade.getHealth()` (observation) | `health()` projection | Optional: separate from execute path |
| `RuntimeAttestationPanel` | Truth provider | Presentation only (Type C) |
| `wasmLoader` (observation callers) | **Remove observation use** | R-4C removes attestation/uaec deps |

---

## What R-4B Does NOT Do

- No `RuntimeKernel` modifications
- No dispatcher, registry, or backend changes
- No `RuntimeTruthProvider` rewiring
- No `runtimeAttestation` migration
- No `uaecHealth` migration
- No wrapper removal (R-5)
- No execution behavior changes
- No Engine Contract, provenance, Calendar, or Cosmology changes

**Architecture only.**

---

## Success Criteria

| Criterion | Requirement | Status |
|-----------|-------------|--------|
| Runtime truth ownership frozen | âœ“ | âœ“ Part 1 |
| `RuntimeStatus` defined | âœ“ | âœ“ Part 2 |
| `RuntimeHealth` defined | âœ“ | âœ“ Part 2 |
| Projection model frozen | âœ“ | âœ“ Part 3 |
| Observer taxonomy defined | âœ“ | âœ“ Parts 4, 9 |
| Health ownership defined | âœ“ | âœ“ Part 5 |
| Readiness ownership defined | âœ“ | âœ“ Part 6 |
| Capability ownership defined | âœ“ | âœ“ Part 7 |
| Attestation charter frozen | âœ“ | âœ“ Part 8 |
| Observer rules frozen | âœ“ | âœ“ Part 10 |
| Ownership matrix finalized | âœ“ | âœ“ Part 11 |
| Dependency graph finalized | âœ“ | âœ“ Part 12 |

---

## Freeze Statement

**R-4B freezes the semantic ownership of runtime observation.**

| Phase | Certified domain |
|-------|------------------|
| R-3 | Execution ownership |
| **R-4B** | **Observation ownership** |

`RuntimeKernel.status()` and `RuntimeKernel.health()` are the only canonical producers of runtime truth. Every other runtime-facing component is classified as projection, presentation, compatibility, or adjacent provenance.

Information flows strictly:

```
RuntimeKernel â†’ Projection â†’ Presentation â†’ UI
```

No behavior changes occur in R-4B.

This document is the architectural foundation for **R-4C â€” Runtime Truth Consumer Migration**, where parallel truth producers identified in R-4A will be rewired to consume `RuntimeKernel` truth while preserving identical runtime execution behavior.

---

## Migration History

| Phase | Deliverable |
|-------|-------------|
| R-4A | Runtime Observability Audit â€” parallel truths identified |
| **R-4B** | **Runtime Truth Ownership Design (this document)** |
| R-4C | Runtime Truth Consumer Migration (implementation) |
| R-4D | Observability Freeze Certification |

---

*Frozen architectural contract. No code changes in R-4B.*
