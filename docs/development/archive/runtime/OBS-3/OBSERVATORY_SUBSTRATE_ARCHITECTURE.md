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
# Observatory Substrate Architecture

**Status:** Frozen design Â· Architectural reference (OBS-1B)  
**Version:** Observatory Substrate 1.0 (design)  
**Date:** 2026-07-09  
**Mode:** Architecture design only Â· No implementation  
**Authority:** Runtime 1.0 Certified (R-5E) Â· [OBS-1A Observatory Bootstrap Audit](./OBSERVATORY_BOOTSTRAP_AUDIT.md) (complete)

This document defines **what the Observatory substrate is supposed to be** â€” independent of today's implementation. It is the architectural counterpart to [RUNTIME_SPECIFICATION.md](../runtime/RUNTIME_SPECIFICATION.md).

Implementation gaps identified in OBS-1A are acknowledged as **current state**, not as design goals. OBS-2 and later phases implement toward this architecture.

---

## Table of Contents

1. [Purpose](#1-purpose)
2. [Ownership Boundaries](#2-ownership-boundaries)
3. [Canonical Layer Diagram](#3-canonical-layer-diagram)
4. [Canonical Bootstrap Sequence](#4-canonical-bootstrap-sequence)
5. [Canonical Asset Topology](#5-canonical-asset-topology)
6. [Substrate Responsibilities](#6-substrate-responsibilities)
7. [Runtime Relationship](#7-runtime-relationship)
8. [Architectural Invariants](#8-architectural-invariants)
9. [Future Extensibility](#9-future-extensibility)
10. [OBS Roadmap](#10-obs-roadmap)

---

## 1. Purpose

### What Observatory Is

The **Observatory** is Orae Aevara's primary **presentation surface** for live cosmological state. It renders contract-shaped view models â€” astronomy, astrology, and developer projections of the same underlying scientific truth â€” for human interpretation.

Observatory is a **Runtime client**. It requests cosmology contract operations and renders results. It does not execute science, does not bootstrap Python, and does not own backend lifecycle.

### What Observatory Is Not

| Observatory is notâ€¦ | Becauseâ€¦ |
|---------------------|----------|
| A second runtime | Execution authority is certified in Runtime 1.0 |
| A Pyodide host | Python execution belongs to the Pyodide substrate |
| A COSMOLOGY module | Scientific computation belongs to the COSMOLOGY package |
| A build pipeline | Asset staging belongs to distribution/provenance layers |

### Canonical Ownership Statement

```
Runtime owns execution.
Observatory owns presentation.
Cosmology Backend owns backend lifecycle.
Pyodide Substrate owns Python execution environment.
COSMOLOGY owns scientific computation.
```

### Relationship to Runtime 1.0

Runtime 1.0 is **frozen and certified**. This document does not modify Runtime semantics, ABI, or invariants. Observatory substrate architecture **extends below** the Runtime backend boundary â€” the same position WASM substrate occupies for the calendar backend.

OBS-1A confirmed Observatory correctly integrates with Runtime at the Application SDK and kernel layers. OBS-1B designs what must exist **below** the cosmology backend so that integration can succeed in all deployment targets.

---

## 2. Ownership Boundaries

Every responsibility has exactly one canonical owner. Adjacent layers may **consume** outputs but must not **own** the concern.

### Master Ownership Table

| Responsibility | Canonical Owner | May consume | Must not own |
|----------------|-----------------|-------------|--------------|
| Execution routing | RuntimeKernel | Backends | UI, substrates |
| Backend selection | Dispatcher | RuntimeKernel | Backends, UI |
| Backend identity & registry lookup | BackendRegistry | RuntimeKernel | Substrates |
| Cosmology backend lifecycle | Cosmology Backend | RuntimeKernel | Pyodide substrate internals |
| Calendar backend lifecycle | Calendar Backend | RuntimeKernel | WASM substrate internals |
| Pyodide runtime bootstrap | Pyodide Substrate | Cosmology Backend | Runtime, UI |
| Python interpreter lifecycle | Pyodide Substrate | Cosmology Backend | Runtime |
| Python package mounting (VFS) | Pyodide Substrate | Cosmology Backend | COSMOLOGY |
| Python bridge (invoke/export) | Pyodide Substrate | Cosmology Backend | Runtime |
| COSMOLOGY scientific computation | COSMOLOGY package | Pyodide Substrate | Runtime, UI, Observatory |
| Contract envelope formatting (UI consumption) | Application SDK (RuntimeContractClient) | UI | Runtime kernel |
| Contract envelope wire format (execution) | Runtime + backends | Application SDK | UI |
| Runtime truth (status / health) | RuntimeKernel | Projections, providers | Observatory |
| Readiness & capability projections | Projection layer | UI, providers | Substrates |
| Observatory UI & view model rendering | Observatory (presentation) | Application SDK | Runtime, substrates |
| Scientific asset builds (zip, wheels) | Build / provenance pipeline | Distribution | Runtime, UI |
| Offline asset staging for shells | Distribution / UAEC layer | Substrates at load time | Observatory |

### Reinforcing Principle

> **Runtime owns execution. Substrates own computation.**

Runtime answers: *which backend, when, and under what lifecycle rules*.  
Substrates answer: *how that backend's engine runs on this platform*.  
COSMOLOGY answers: *what the science means*.

No layer may collapse these questions into one module.

---

## 3. Canonical Layer Diagram

Conceptual hierarchy only â€” no implementation filenames.

```mermaid
flowchart TB
  subgraph presentation [Presentation Layer]
    OBS[Observatory UI]
  end

  subgraph application [Application SDK]
    SDK[Contract Client & Facade]
  end

  subgraph runtime_abi [Runtime Public ABI]
    RK[Runtime Kernel]
  end

  subgraph runtime_internal [Runtime Internals]
    DISP[Dispatcher]
    REG[Backend Registry]
  end

  subgraph backends [Backend Adapters]
    CAL[Calendar Backend]
    COS[Cosmology Backend]
  end

  subgraph substrates [Execution Substrates]
    WASM[WASM Substrate]
    PYO[Pyodide Substrate]
  end

  subgraph science [Scientific Packages]
    CALSCI[Calendar Artifact Engine]
    COSMO[COSMOLOGY Package]
  end

  OBS --> SDK
  SDK --> RK
  RK --> DISP
  DISP --> REG
  REG --> CAL
  REG --> COS
  CAL --> WASM
  COS --> PYO
  WASM --> CALSCI
  PYO --> COSMO
  COSMO --> COMP[Scientific Computation]
```

### Layer Semantics

| Layer | Owns | Does not own |
|-------|------|--------------|
| Observatory UI | Rendering, interaction, presentation guards | Execution, Python, assets |
| Application SDK | Ergonomic contract access, envelope parse for UI | Routing, backend lifecycle |
| Runtime Public ABI | Execute, observe, lifecycle coordination | Scientific engines |
| Backends | Adapter contract to one substrate | Cross-backend routing |
| Substrates | Platform engine bootstrap & bridge | Contract routing, UI |
| COSMOLOGY | Scientific algorithms & view models | Platform, Runtime, UI |

---

## 4. Canonical Bootstrap Sequence

This is the **intended** bootstrap architecture â€” the target behavior OBS-2+ should implement. Order and ownership matter more than timing details.

### Phase A â€” Application Request (Passive UI)

1. Observatory UI requests cosmology contract data through Application SDK.
2. Application SDK forwards execution to Runtime kernel (no substrate contact).
3. No Pyodide initialization occurs as a side effect of UI mount or observation.

### Phase B â€” Runtime Routing (Authoritative)

4. RuntimeKernel receives `executeQuery` for a cosmology contract operation.
5. Dispatcher classifies the operation to the cosmology backend route.
6. RuntimeKernel ensures cosmology backend lifecycle state permits execution (lazy init on first routed execute â€” consistent with Runtime 1.0).

### Phase C â€” Backend Delegation (Adapter)

7. Cosmology Backend transitions from uninitialized â†’ initializing.
8. Cosmology Backend requests substrate readiness through the **substrate interface** (not implementation).
9. Cosmology Backend does not select CDN URLs, Metro shims, or Python import paths.

### Phase D â€” Substrate Bootstrap (Engine Environment)

10. Pyodide Substrate acquires a platform-appropriate Pyodide runtime from **local staged assets** in release/offline targets (never from ambient network in certified offline mode).
11. Substrate creates the Python interpreter environment (interpreter + stdlib + WASM runtime).
12. Substrate mounts the curated COSMOLOGY package into the virtual filesystem at a stable mount point.
13. Substrate registers the Python bridge surface (stable entry functions callable by the backend adapter).
14. Substrate reports readiness to the backend adapter.

### Phase E â€” Backend Ready (Lifecycle)

15. Cosmology Backend transitions to **ready**.
16. RuntimeKernel records backend structural state via `status()`; operational health via `health()`.
17. Backend readiness is visible to Runtime truth; UI readiness remains a **projection**, not a substrate probe.

### Phase F â€” Contract Execution (Science)

18. RuntimeKernel invokes backend `execute` with contract operation and parameters.
19. Cosmology Backend delegates to substrate bridge â†’ COSMOLOGY public API.
20. COSMOLOGY performs scientific computation; returns structured result to substrate.
21. Substrate returns raw result to backend; backend returns contract envelope JSON to kernel.
22. Application SDK parses envelope for UI; Observatory renders view model.

### Bootstrap Invariants (Sequence)

| Rule | Detail |
|------|--------|
| UI never bootstraps substrate | Observatory mount â‰  Pyodide init |
| Observation never bootstraps substrate | Runtime `status()` / `health()` remain passive |
| Execution bootstraps substrate | First routed cosmology `executeQuery` may init |
| Substrate init is idempotent | Repeated calls do not recreate interpreter |
| COSMOLOGY mount precedes first scientific call | Bridge functions exist before `execute` |

---

## 5. Canonical Asset Topology

Architectural ownership of assets â€” **not** build tooling design.

### Design Principle

> **Release and offline-certified targets must not depend on ambient network for substrate bootstrap.**  
> Scientific assets are built once, provenanced, staged per shell, and consumed by substrates at load time.

### Asset Ownership Table

| Asset | What it is | Built by | Staged by | Consumed by | Load mechanism (conceptual) |
|-------|------------|----------|-----------|-------------|----------------------------|
| `engine.wasm` | Calendar WASM engine | WASM build pipeline | Distribution / UAEC â†’ shell asset roots | WASM Substrate | Local instantiate |
| `pyodide.js` | Pyodide loader script | Upstream Pyodide release (pinned version) | Distribution â†’ shell asset roots | Pyodide Substrate | Local script or bundle injection |
| `pyodide.wasm` | Pyodide core WASM | Upstream Pyodide release (pinned) | Distribution â†’ shell asset roots (with stdlib tree) | Pyodide Substrate | Local fetch from staged index root |
| Python stdlib | Pyodide-bundled standard library | Upstream Pyodide release | Distribution â†’ staged Pyodide index directory | Pyodide Substrate | Pyodide `indexURL` local root |
| `cosmology_bundle.zip` | Curated COSMOLOGY Python modules | COSMOLOGY build pipeline | Distribution â†’ shell artifact roots | Pyodide Substrate | Local fetch + VFS mount |

### Staging vs Consumption Separation

| Role | Responsibility |
|------|----------------|
| **Build** | Produce immutable artifacts with provenance witnesses |
| **Distribution (UAEC)** | Assemble unified artifact set; mirror to per-shell roots |
| **Shell packaging** | Place assets where offline runtime can reach them without CDN |
| **Substrate** | Load only from staged locations appropriate to the active shell |
| **Runtime** | Never loads substrate assets directly |
| **Observatory** | Never references substrate assets |

### Per-Shell Staging Intent (Architectural)

| Deployment shell | Staging intent |
|------------------|----------------|
| Expo / static web export | All Pyodide index files + cosmology bundle co-located under export artifact tree |
| Tauri / desktop embedded | Same artifact set embedded in application bundle |
| Mobile offline (wasm/release) | Same artifact set in app asset bundle |
| Node / CI tests | May use repo-direct or zip-bytes injection via test harness â€” not a product path |

### What Must Not Happen (Target Architecture)

- Pyodide Substrate defaulting to public CDN in release/offline mode
- COSMOLOGY bundle existing only in `dist/` without shell mirror
- Observatory or Runtime fetching scientific assets independently
- Multiple incompatible Pyodide bootstrap modules in the same shell

---

## 6. Substrate Responsibilities

### Inside the Pyodide Substrate

The Pyodide Substrate is the **platform execution environment** for cosmology. It owns everything required to run COSMOLOGY Python on a host platform.

| Responsibility | Description |
|----------------|-------------|
| **Acquire Pyodide** | Load loader, core WASM, and stdlib from staged assets for the active shell |
| **Create interpreter** | Initialize single shared Pyodide instance per process/shell policy |
| **Mount VFS** | Write curated package files into Pyodide virtual filesystem |
| **Mount COSMOLOGY** | Install `cosmology_bundle` at stable mount point; wire `sys.path` |
| **Expose Python bridge** | Register stable callable surface for backend adapter (compute, live, metadata) |
| **Lifecycle** | Init, ready, failed, shutdown, reset â€” coordinated with backend adapter |
| **Cleanup** | Release interpreter resources on backend shutdown |
| **Platform adaptation** | Single substrate interface; platform-specific loaders are internal |

### Outside the Pyodide Substrate

| Concern | Owner |
|---------|-------|
| Runtime routing | Dispatcher + RuntimeKernel |
| Backend identity | BackendRegistry |
| Backend lifecycle coordination | Cosmology Backend adapter |
| Contract operation semantics | Runtime + contract v1 |
| Envelope parse/validate for UI | Application SDK |
| Observatory rendering | Observatory UI |
| Readiness projections | Runtime projection layer |
| Scientific algorithms | COSMOLOGY package |
| Provenance & release locks | Distribution layer |

### Substrate Interface (Architectural â€” Not Code)

The Cosmology Backend depends on an abstract **substrate interface**, not Pyodide internals:

| Operation | Semantics |
|-----------|-----------|
| `initialize()` | Acquire engine + mount COSMOLOGY; idempotent |
| `execute(op, params)` | Run scientific operation; return serializable result |
| `health()` | Report substrate operational state |
| `status()` | Report structural lifecycle state |
| `shutdown()` | Release engine resources |

Platform-specific Pyodide loading is **inside** the substrate implementation. The backend sees only the interface.

---

## 7. Runtime Relationship

### Integration Model

Runtime interacts with the Pyodide Substrate **only through the Cosmology Backend adapter**. There is no direct Runtime â†’ Pyodide path.

```
RuntimeKernel.executeQuery()
  â†’ Cosmology Backend (adapter)
    â†’ Substrate Interface
      â†’ Pyodide Substrate (implementation)
        â†’ COSMOLOGY
```

### Backend Independence from Substrate Implementation

The Cosmology Backend adapter should depend on the **substrate interface**, not on whether the implementation is:

| Implementation | Architectural role |
|----------------|-------------------|
| Pyodide (browser/desktop) | Primary product substrate |
| CPython (dev / CI reference) | Optional reference substrate |
| Native Rust extension | Hypothetical future substrate |
| Remote execution service | Hypothetical future substrate |

This is an **architectural goal**. Today's implementation is Pyodide-specific; OBS-2+ should converge adapter code toward interface boundaries without changing Runtime 1.0.

### What Runtime Knows About Substrates

| Runtime knows | Runtime does not know |
|---------------|---------------------|
| Backend id: `cosmology` | Pyodide index URLs |
| Backend lifecycle states | VFS mount paths |
| Backend health status | Python import graph |
| Envelope JSON from execute | COSMOLOGY internal modules |

### What Observatory Knows About Runtime

| Observatory knows | Observatory does not know |
|-------------------|---------------------------|
| Contract view models | Backend ids |
| Application SDK shortcuts | Pyodide existence |
| Presentation error messages | Substrate asset paths |

OBS-1A evidence: Observatory already conforms to the right-hand column. Substrate failures surface as contract errors â€” not as architectural violations.

---

## 8. Architectural Invariants

Constitutional laws for Observatory and substrate. Violations require explicit architecture revision â€” not silent implementation drift.

### Substrate Invariants

| ID | Law |
|----|-----|
| **S1** | Runtime never owns scientific computation. |
| **S2** | Substrates never own routing. |
| **S3** | Observatory never bypasses Runtime. |
| **S4** | COSMOLOGY never knows about Runtime. |
| **S5** | Runtime executes contracts; substrates execute engines. |
| **S6** | Scientific packages remain platform-independent. |
| **S7** | Browser, desktop, and future native targets share identical scientific semantics. |

### Extended Invariants

| ID | Law |
|----|-----|
| **S8** | Substrate bootstrap is a side effect of routed execution â€” not of UI mount or passive observation. |
| **S9** | Release/offline shells must not require ambient network for substrate bootstrap. |
| **S10** | One cosmology backend adapter; one active substrate implementation per shell. |
| **S11** | Substrate lifecycle is owned by the backend adapter; Runtime coordinates adapter lifecycle. |
| **S12** | COSMOLOGY is mounted â€” not forked, not reimplemented â€” inside the substrate. |
| **S13** | Application SDK parses envelopes; substrates return results to backends as envelopes or raw serializable values per backend contract. |
| **S14** | Asset provenance is established at build time; substrates verify or consume provenance â€” they do not invent assets. |
| **S15** | Observatory presentation errors must not be interpreted as scientific truth failures without contract envelope evidence. |

### Dependency Invariants (Align with Runtime 1.0)

```
UI â†’ Application SDK â†’ Runtime Public ABI â†’ Backends â†’ Substrates â†’ Scientific Packages
```

No layer may bypass its immediate dependency. Observatory must not import substrate modules. Substrates must not import Observatory or UI.

---

## 9. Future Extensibility

The substrate model generalizes beyond Pyodide. Runtime 1.0 backend architecture already supports multiple backends; substrates are the **engine implementations** behind those backends.

### Multi-Backend Vision

```mermaid
flowchart LR
  RK[Runtime Kernel]
  RK --> CB[Calendar Backend]
  RK --> COB[Cosmology Backend]
  RK --> MLB[Future ML Backend]
  RK --> SIMB[Future Simulation Backend]

  CB --> WASM[WASM Substrate]
  COB --> PYO[Pyodide Substrate]
  MLB --> ONNX[ONNX Substrate]
  SIMB --> NATIVE[Native Rust Substrate]
```

| Backend | Substrate (design) | Scientific package |
|---------|------------------|-------------------|
| Calendar | WASM Substrate | Calendar artifact engine |
| Cosmology | Pyodide Substrate | COSMOLOGY |
| Future ML | ONNX / native inference substrate | Model packages |
| Future Simulation | Native compute substrate | Simulation kernels |

### Stability Guarantee

Adding a backend or swapping a substrate implementation **must not** require:

- Runtime 2.0 ABI changes
- Observatory UI changes
- COSMOLOGY semantic changes

It may require:

- New backend adapter (Runtime Tier 2)
- New substrate implementation (below Runtime)
- New asset topology entries (distribution layer)

### Observatory Extensibility

Observatory remains a **view model consumer**. New scientific capabilities appear as new contract operations routed to appropriate backends. Observatory adds presentation sections â€” not execution paths.

---

## 10. OBS Roadmap

Observatory maturation follows the [Orae Architecture Freeze Cycle](../development/ARCHITECTURE_FREEZE_CYCLE.md), paralleling Runtime R-3 through R-5.

| Phase | Name | Mode | Status |
|-------|------|------|--------|
| **OBS-1A** | Bootstrap Audit | Investigation Â· evidence only | âœ“ Complete |
| **OBS-1B** | Substrate Architecture | Design only Â· this document | âœ“ Complete |
| **OBS-2** | Canonical Bootstrap Implementation | Mechanical Â· implement Â§4 sequence | Pending |
| **OBS-3** | Asset Topology & Offline Packaging | Stage Â§5 assets; eliminate CDN dependency in release | Pending |
| **OBS-4** | Lifecycle & Readiness Certification | Certify substrate lifecycle + Runtime health integration | Pending |
| **OBS-5** | Observatory 1.0 Freeze | Specification + certification + publication | Pending |

### Phase Intent (No Implementation Detail)

**OBS-2 â€” Canonical Bootstrap Implementation**  
Implement the Â§4 bootstrap sequence: single substrate module graph, backend â†’ interface â†’ Pyodide, Metro-safe browser entry, no dual bootstrap paths.

**OBS-3 â€” Asset Topology & Offline Packaging**  
Implement Â§5 asset model: Pyodide index tree + cosmology bundle staged for every certified shell; provenance witnesses; offline load paths.

**OBS-4 â€” Lifecycle & Readiness Certification**  
Certify: lazy init on execute only; passive observation; backend ready vs substrate ready; Observatory end-to-end on static export and Tauri.

**OBS-5 â€” Observatory 1.0 Freeze**  
Produce `docs/observatory/` canonical spec, constitution, snapshot â€” mirroring Runtime R-5D/R-5E publication model.

### Success Criteria for Observatory 1.0 (Forward-Looking)

Observatory 1.0 is complete when:

- Observatory renders live COSMOLOGY view models in all certified offline shells
- Substrate bootstrap uses local staged assets only in release mode
- Runtime 1.0 invariants remain satisfied (no bypass, no parallel truth)
- Substrate architecture is specified, certified, and published
- Build pipeline produces export artifacts without substrate-related failures

---

## Relationship to OBS-1A Findings

| OBS-1A finding | Architectural response (this document) |
|----------------|----------------------------------------|
| jsDelivr CDN default | Violates **S9** â€” OBS-3 addresses via Â§5 staging |
| Metro static export failure | Violates single-substrate graph â€” OBS-2 addresses via Â§4/Â§6 |
| Dual bootstrap modules | Violates **S10** â€” OBS-2 unifies behind substrate interface |
| cosmology_bundle not in Expo assets | Violates Â§5 staging model â€” OBS-3 addresses |
| Runtime integration correct | Confirms **S3**, **S5** â€” no Runtime redesign required |

---

## Related Documents

| Document | Role |
|----------|------|
| [OBSERVATORY_BOOTSTRAP_AUDIT.md](./OBSERVATORY_BOOTSTRAP_AUDIT.md) | OBS-1A evidence (current state) |
| [RUNTIME_SPECIFICATION.md](../runtime/RUNTIME_SPECIFICATION.md) | Runtime layers above substrate |
| [RUNTIME_CONSTITUTION.md](../runtime/RUNTIME_CONSTITUTION.md) | Runtime laws substrates must not violate |
| [ARCHITECTURE_FREEZE_CYCLE.md](./ARCHITECTURE_FREEZE_CYCLE.md) | Maturation methodology for OBS-5 |

---

*OBS-1B complete Â· Target architecture defined Â· Implementation deferred to OBS-2*
