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
# Runtime Artifact Specification

**Status:** Frozen design Â· Architectural reference (OBS-3B)  
**Version:** Executable Runtime Bundle 1.0 (design)  
**Date:** 2026-07-09  
**Mode:** Architecture design only Â· No implementation  
**Authority:** Runtime 1.0 Certified (R-5E)

**Prerequisites:**

- [OBS-1A Observatory Bootstrap Audit](../development/OBSERVATORY_BOOTSTRAP_AUDIT.md) âœ“
- [OBS-1B Observatory Substrate Architecture](../development/OBSERVATORY_SUBSTRATE_ARCHITECTURE.md) âœ“
- [OBS-2 Canonical Bootstrap Implementation](../development/OBS_2_IMPLEMENTATION_REPORT.md) âœ“
- [OBS-3A Runtime Artifact Audit](../development/RUNTIME_ARTIFACT_AUDIT.md) âœ“

This document defines **what a complete Orae Aevara runtime artifact system must mean** â€” independent of today's fragmented distribution. It is the architectural counterpart to [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md) for the **distribution plane** below substrates.

OBS-3A established current reality: WASM artifacts are largely provenance-managed and offline-capable; COSMOLOGY scientific packages are bundled; Pyodide runtime is external and CDN-dependent; shell mirrors are incomplete. **This document defines the target.** OBS-3C through OBS-3E implement toward it.

Runtime 1.0 semantics, ABI, and invariants are **unchanged**. This specification extends **below** the substrate boundary into build, distribution, and provenance â€” the fourth architectural boundary.

---

## Table of Contents

1. [Purpose](#1-purpose)
2. [Runtime Bundle Definition](#2-runtime-bundle-definition)
3. [Ownership Boundaries](#3-ownership-boundaries)
4. [Artifact Classes](#4-artifact-classes)
5. [Runtime Bundle Manifest](#5-runtime-bundle-manifest)
6. [Provenance & Witness Chain](#6-provenance--witness-chain)
7. [Distribution Architecture](#7-distribution-architecture)
8. [Shell Requirements](#8-shell-requirements)
9. [Engine Package Model](#9-engine-package-model)
10. [Pyodide as a First-Class Runtime Dependency](#10-pyodide-as-a-first-class-runtime-dependency)
11. [UAEC Relationship](#11-uaec-relationship)
12. [Architectural Invariants](#12-architectural-invariants)
13. [Extensibility](#13-extensibility)
14. [OBS Roadmap](#14-obs-roadmap)

---

## 1. Purpose

### What This Document Defines

The **Executable Runtime Bundle** is the canonical distribution unit for Orae computation. It is the complete, immutable set of execution dependencies required for certified Runtime operation on a given shell â€” assembled from provenanced artifacts, verified before deployment, and consumed by substrates through a resolved handle.

This specification answers:

> **What exact computational universe is being executed?**

### What a Runtime Bundle Is


| Property                                     | Meaning                                                                                    |
| -------------------------------------------- | ------------------------------------------------------------------------------------------ |
| **Immutable execution dependency set**       | All binaries, interpreters, scientific packages, and witnesses needed for routed execution |
| **Assembled from provenanced artifacts**     | Every member has build-time identity; nothing is ambient or assumed                        |
| **Substrate-agnostic at the contract level** | Bundle semantics do not vary by shell; only staging layout may differ                      |
| **Consumed by backend substrates**           | Backends delegate; substrates load engines and scientific packages from the bundle         |
| **Independent of presentation**              | Observatory, UI assets, and branding are outside the bundle                                |


### What a Runtime Bundle Is Not


| Runtime Bundle is notâ€¦     | Becauseâ€¦                                                                       |
| -------------------------- | ------------------------------------------------------------------------------ |
| A UI asset folder          | Presentation assets are application concerns                                   |
| A CDN directory            | Distribution must not depend on ambient network for certified releases         |
| A backend implementation   | Backends adapt contracts; they do not own artifact topology                    |
| A scientific package       | COSMOLOGY and calendar data are *members* of the bundle, not the bundle itself |
| A substrate implementation | Substrates execute engines; distribution assembles what they consume           |
| Runtime itself             | Runtime routes and coordinates; it never loads artifact files                  |


### Canonical Ownership Statement

```
Runtime owns execution.
Backends own contract adaptation.
Substrates own engine execution.
Distribution owns artifact assembly.
Build owns artifact creation.
Provenance owns identity verification.
COSMOLOGY owns scientific computation.
Observatory owns presentation.
```

### Core Architectural Principle

**Artifacts are not discovered by execution engines.**


| Layer            | Responsibility                                      |
| ---------------- | --------------------------------------------------- |
| **Build**        | Creates immutable artifacts                         |
| **Distribution** | Assembles Runtime Bundles                           |
| **Shell**        | Stages bundles into deployment environments         |
| **Substrate**    | Consumes **resolved** bundles                       |
| **Runtime**      | Executes contracts (never loads artifacts directly) |


No substrate may infer artifact topology from environment defaults, CDN assumptions, repository layouts, or shell-specific path conventions.

### Relationship to Runtime 1.0

[RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md) defines execution, observation, and ABI. [OBS-1B](../development/OBSERVATORY_SUBSTRATE_ARCHITECTURE.md) defines substrate behavior below backends. **This document defines what substrates must receive** from distribution â€” closing the gap OBS-3A documented between provenance-managed WASM and unmanaged Pyodide.

---

## 2. Runtime Bundle Definition

### Formal Definition

```
Executable Runtime Bundle
  = Engine Packages
  + Scientific Packages
  + Substrate Dependencies
  + Runtime Metadata
  + Provenance Witnesses
```

A Runtime Bundle is a **versioned, witness-bound package** that fully describes one deployable execution environment for Orae Aevara on a certified shell class.

### Conceptual Topology

The following layout is **conceptual architecture only**. OBS-3B does not prescribe implementation paths, directory names on disk, or shell-specific staging layouts. Distribution translates this model into shell layouts; substrates receive a resolved view.

```
runtime_bundle/
â”‚
â”œâ”€â”€ manifest.json                    â† Runtime Bundle Manifest (Â§5)
â”‚
â”œâ”€â”€ engines/
â”‚   â”‚
â”‚   â”œâ”€â”€ calendar/                    â† Calendar Engine Package
â”‚   â”‚   â”œâ”€â”€ engine.wasm
â”‚   â”‚   â”œâ”€â”€ wasmManifest.json
â”‚   â”‚   â””â”€â”€ calendar witnesses       â† freeze / SHA / capability records
â”‚   â”‚
â”‚   â””â”€â”€ cosmology/                   â† Cosmology Engine Package
â”‚       â”œâ”€â”€ pyodide/                 â† Substrate dependency (interpreter)
â”‚       â”‚   â”œâ”€â”€ pyodide.js
â”‚       â”‚   â”œâ”€â”€ pyodide.wasm
â”‚       â”‚   â”œâ”€â”€ stdlib/
â”‚       â”‚   â””â”€â”€ wheels/
â”‚       â”‚
â”‚       â””â”€â”€ cosmology_bundle.zip     â† Scientific package mount
â”‚
â””â”€â”€ witnesses/
    â”œâ”€â”€ release.lock.json            â† Release parity witness (when applicable)
    â”œâ”€â”€ uaec_manifest.json           â† UAEC calendar package witness (Â§11)
    â””â”€â”€ provenance records           â† Per-artifact and per-bundle witnesses
```

### Bundle Completeness Criterion

A Runtime Bundle is **complete** when every artifact required for **all routed operations on the target shell** is present locally, witness-linked in `manifest.json`, and verifiable without ambient network access.

OBS-3A finding: today's UAEC unified bundle satisfies **calendar completeness** only partially and **cosmology completeness** not at all (Pyodide runtime excluded; cosmology zip omitted from Expo mirror). A complete Runtime Bundle is the **superset** of UAEC plus managed engine dependencies.

### Resolved Runtime Bundle

Substrates do not read the conceptual tree directly. Distribution provides:

```
ResolvedRuntimeBundle
  â”œâ”€â”€ manifest: RuntimeBundleManifest
  â”œâ”€â”€ engine_handles: { calendar, cosmology, ... }
  â”œâ”€â”€ scientific_handles: { cosmology, calendar_data, ... }
  â””â”€â”€ witness_set: verified identity records
```

Each handle exposes **opaque, shell-resolved locations** (file URIs, asset module IDs, embedded byte ranges) â€” not raw path strings that substrates must interpret.

---

## 3. Ownership Boundaries

Every distribution concern has exactly one canonical owner. Adjacent layers may **consume** or **verify** but must not **define** bundle topology.

### Master Ownership Table


| Responsibility              | Canonical Owner                   | May consume                         | Must not own                 |
| --------------------------- | --------------------------------- | ----------------------------------- | ---------------------------- |
| Scientific meaning          | COSMOLOGY                         | Substrates (via mount)              | Build, Distribution, Runtime |
| Engine implementation       | Engine package (WASM, Pyodide, â€¦) | Substrates                          | Distribution layout          |
| Scientific package curation | Build (from COSMOLOGY source)     | Distribution, Substrates            | Runtime                      |
| Artifact creation           | Build pipeline                    | Distribution                        | Substrates, Runtime          |
| Artifact assembly           | Distribution layer                | Shell staging                       | Substrates                   |
| Bundle manifest generation  | Distribution layer                | Provenance, Shells                  | Substrates                   |
| Provenance validation       | Provenance system                 | Distribution, Shells, Certification | Substrates (verify only)     |
| Shell-specific staging      | Shell / Distribution              | Substrates (resolved handles)       | Substrates (path discovery)  |
| Engine loading              | Substrate                         | Resolved bundle handles             | Distribution topology        |
| Contract routing            | Runtime                           | Backends                            | Artifact paths               |
| Presentation                | Observatory / Application SDK     | Runtime projections                 | Any artifact                 |


### Critical Law

> **Substrates consume bundles. Substrates do not define bundles.**

Substrates may **verify** witness records attached to a resolved bundle. They may not **choose** CDN URLs, default fetch paths, repository walk fallbacks, or shell directory conventions in certified release modes.

### Build vs Distribution vs Shell

```mermaid
flowchart TB
  subgraph build [Build Layer]
    SRC[Source trees]
    ART[Immutable artifacts]
    SRC --> ART
  end

  subgraph dist [Distribution Layer]
    ASM[Bundle assembly]
    MAN[manifest.json]
    WIT[Witness binding]
    ART --> ASM --> MAN
    ASM --> WIT
  end

  subgraph shell [Shell Layer]
    STG[Staged bundle]
    MAN --> STG
    WIT --> STG
  end

  subgraph exec [Execution Layer]
    SUB[Substrate]
    RT[Runtime]
    STG -->|ResolvedRuntimeBundle| SUB
    RT -->|executeQuery| SUB
  end
```



**Runtime never loads artifacts directly.** Backends receive lifecycle signals from Runtime; substrates receive bundle handles from Distribution (injected at shell bootstrap or first substrate init â€” OBS-3D defines mechanism; OBS-3B defines requirement).

---

## 4. Artifact Classes

Every executable dependency participates in the same bundle model. No artifact class is exempt from provenance in certified releases.

### 4.1 Engine Artifacts

**Definition:** Platform-specific binaries or interpreter runtimes that execute contract operations delegated by a substrate.


| Example                                                        | Backend            | Substrate         | Bundle member             |
| -------------------------------------------------------------- | ------------------ | ----------------- | ------------------------- |
| `engine.wasm`                                                  | Calendar           | WASM substrate    | Calendar Engine Package   |
| Pyodide runtime (`pyodide.js`, `pyodide.wasm`, stdlib, wheels) | Cosmology          | Pyodide substrate | Cosmology Engine Package  |
| Future ONNX model runtime                                      | ML backend         | ONNX substrate    | ML Engine Package         |
| Future native `.so` / `.dll` compute lib                       | Simulation backend | Native substrate  | Simulation Engine Package |


Engine artifacts are **replaceable implementations** behind stable backend contracts. Swapping an engine package must not require Runtime ABI changes.

### 4.2 Scientific Packages

**Definition:** Platform-independent scientific data and code mounted or embedded by substrates. Scientific semantics live here â€” not in engines or Runtime.


| Example                                          | Mount mechanism           | Bundle member            |
| ------------------------------------------------ | ------------------------- | ------------------------ |
| `cosmology_bundle.zip` (curated COSMOLOGY `.py`) | Pyodide VFS mount         | Cosmology Engine Package |
| Calendar `artifact_pack.json`                    | Embedded in WASM at build | Calendar Engine Package  |
| Future simulation kernels                        | Native load / WASM embed  | Per-engine package       |


Scientific packages remain **platform-independent source trees or archives**. Build curates; substrates mount; COSMOLOGY owns meaning.

### 4.3 Runtime Metadata

**Definition:** Declarative records describing versions, compatibility, and capabilities â€” consumed by distribution, certification, and optional runtime identity surfaces. Not wire-format contract data.


| Example                       | Purpose                                            |
| ----------------------------- | -------------------------------------------------- |
| Engine version constants      | Identity alignment across witnesses                |
| Runtime compatibility version | Bundle â†” Runtime 1.x certification                 |
| Capability declarations       | Which ops each engine package supports             |
| Cross-engine version links    | Cosmology version â†” calendar version â†” Pyodide pin |


Metadata is **authored at build/distribution** and **referenced in the bundle manifest**. It is not inferred at runtime from scattered JSON files.

### 4.4 Witness Artifacts

**Definition:** Cryptographic or structural identity records binding artifacts to sources, builds, and releases.


| Example                                  | Binds                              |
| ---------------------------------------- | ---------------------------------- |
| SHA256 records                           | File content identity              |
| `contract.freeze.lock.json`              | WASM â†” contract â†” golden coverage  |
| `aevara_state` witness                   | Temporal fingerprint               |
| `.orae-cosmology-bundle-provenance.json` | Cosmology zip identity             |
| `uaec_manifest.json`                     | UAEC calendar package member SHAs  |
| `release.lock.json`                      | Full release parity chain          |
| FPR / TER                                | Frontend / desktop embed witnesses |
| Bundle manifest hashes                   | Entire Runtime Bundle identity     |


Witness artifacts are **immutable once published** for a given bundle version. Certification compares staged bundle witnesses to expected records.

---

## 5. Runtime Bundle Manifest

### Purpose

The **Runtime Bundle Manifest** (`manifest.json` at bundle root) is the authoritative answer to:

> **What exact universe of computation am I running?**

It is the distribution-plane equivalent of Runtime's `status()` â€” a declarative inventory of everything required for execution, plus witness references for verification.

### Conceptual Schema: `RuntimeBundleManifest`

OBS-3B defines **conceptual fields only**. Implementation schema is OBS-3C.


| Field group           | Purpose                                                      |
| --------------------- | ------------------------------------------------------------ |
| `bundle_version`      | Runtime Bundle format revision                               |
| `runtime_version`     | Certified Runtime compatibility (e.g. `1.0`)                 |
| `bundle_id`           | Unique bundle identity (content-addressed or release-tagged) |
| `engines`             | Inventory of engine packages and their artifact members      |
| `substrates`          | Substrate requirements (interpreter pins, load order)        |
| `scientific_packages` | Scientific package versions and witness refs                 |
| `witnesses`           | References to witness artifacts and expected hashes          |
| `capabilities`        | Declared operation families per engine                       |
| `integrity`           | Bundle-level hash policy                                     |


### Conceptual Example (illustrative only)

```json
{
  "schema": "orae-runtime-bundle/v1",
  "bundle_version": "1.0",
  "runtime_version": "1.0",
  "bundle_id": "<content-address or release tag>",

  "engines": {
    "calendar": {
      "engine_type": "wasm",
      "members": ["engine.wasm", "wasmManifest.json"],
      "scientific_embedded": ["artifact_pack"],
      "witness_refs": ["freeze_lock", "aevara_state"]
    },
    "cosmology": {
      "engine_type": "pyodide",
      "interpreter": {
        "pyodide_version": "0.27.7",
        "members": ["pyodide.js", "pyodide.wasm", "stdlib", "wheels"],
        "witness_refs": ["pyodide_runtime_provenance"]
      },
      "scientific_package": {
        "name": "cosmology_bundle.zip",
        "witness_refs": ["cosmology_bundle_provenance"]
      }
    }
  },

  "substrates": {
    "wasm": { "engine": "calendar" },
    "pyodide": { "engine": "cosmology" }
  },

  "scientific_packages": {
    "cosmology": { "version": "3.0.0", "package": "cosmology_bundle.zip" },
    "calendar": { "version": "calendar_v1-1-1", "embedded_in": "engine.wasm" }
  },

  "witnesses": {
    "bundle_sha256": "<hash of manifest + members>",
    "release_lock_ref": "witnesses/release.lock.json",
    "uaec_manifest_ref": "witnesses/uaec_manifest.json"
  },

  "capabilities": {
    "calendar": ["calendar.*"],
    "cosmology": ["cosmology.*", "state.query"]
  }
}
```

### Manifest Invariants

1. **Completeness:** Every artifact required for certified execution on the target shell class is listed.
2. **Witness linkage:** Every listed member has a witness reference or embedded hash.
3. **No ambient dependencies:** CDN URLs, npm package names, and repository paths must not appear as release defaults in the manifest.
4. **Runtime readability:** Runtime does not parse the manifest for routing. Manifest is for distribution, certification, and substrate resolution.

---

## 6. Provenance & Witness Chain

### Immutable Chain

Provenance flows in one direction. No layer may skip witness binding.

```
Source
  â†“
Build
  â†“
Artifact
  â†“
Runtime Bundle
  â†“
Distribution
  â†“
Shell
  â†“
Execution
```

Every transition has a witness. Certification verifies the chain end-to-end.

### Per-Engine Chains (target)

#### COSMOLOGY scientific package

```
COSMOLOGY/**/*.py (source)
      â†“  build_cosmology_bundle
cosmology_bundle.zip
      â†“  bundle assembly
Runtime Bundle Manifest (scientific_packages.cosmology)
      â†“  release certification
release.lock / bundle witness
      â†“  shell staging
ResolvedRuntimeBundle â†’ Pyodide substrate mount
```

#### WASM calendar engine

```
wasm/ Rust source + calendar artifact
      â†“  build_wasm_engine
engine.wasm (+ embedded artifact_pack)
      â†“  freeze lock + aevara_state
UAEC Calendar Package witnesses
      â†“  bundle assembly
Runtime Bundle Manifest (engines.calendar)
      â†“  distribution
ResolvedRuntimeBundle â†’ WASM substrate load
```

#### Pyodide interpreter (architectural addition)

```
pyodide@<version> (pinned upstream)
      â†“  build: stage + hash + witness
Pyodide Engine Package (pyodide.js, pyodide.wasm, stdlib, wheels)
      â†“  bundle assembly
Runtime Bundle Manifest (engines.cosmology.interpreter)
      â†“  certification
bundle witness + release.lock
      â†“  distribution
ResolvedRuntimeBundle â†’ Pyodide substrate bootstrap
```

**Architectural change from OBS-3A:** Pyodide runtime must receive **equivalent provenance treatment** to `engine.wasm`. Today it is unmanaged and CDN-dependent; the target treats it as a versioned, hashed, witnessed engine package member.

### Witness Layer Responsibilities


| Layer             | Witness responsibility                                                        |
| ----------------- | ----------------------------------------------------------------------------- |
| **Build**         | Per-artifact SHA, freeze locks, cosmology provenance, Pyodide pin witness     |
| **Distribution**  | Bundle manifest hash, UAEC member alignment, cross-artifact version links     |
| **Shell**         | Staged copy matches bundle witness (post-mirror verification)                 |
| **Certification** | `release.lock`, FPR/TER parity, offline completeness (OBS-3E)                 |
| **Substrate**     | Verify witness before first execute (optional policy); never invent witnesses |


### Identity Relationships (required)


| Relationship                                      | Must hold in certified bundle |
| ------------------------------------------------- | ----------------------------- |
| `engine.wasm` SHA â†” freeze lock                   | Yes                           |
| `wasmManifest` â†” `aevara_state` WASM SHA          | Yes                           |
| `cosmology_bundle.zip` SHA â†” cosmology provenance | Yes                           |
| Pyodide version â†” staged files SHA                | Yes (new requirement)         |
| Bundle manifest â†” all member SHAs                 | Yes                           |
| `release.lock` â†” bundle + shell tree              | Yes (release class shells)    |


---

## 7. Distribution Architecture

### Three-Layer Model

#### Build Layer

**Creates** immutable artifacts from source.

- WASM engine build
- Scientific package curation (cosmology zip, calendar pack)
- Pyodide runtime staging (target: OBS-3C)
- Per-artifact witness emission

Build does **not** decide shell layout. Build outputs canonical artifacts to a build artifact store (today: `dist/artifacts/`).

#### Distribution Layer

**Assembles** Runtime Bundles from build artifacts.

- Collect engine packages, scientific packages, substrate dependencies
- Generate `Runtime Bundle Manifest`
- Bind witnesses
- Emit `ResolvedRuntimeBundle` descriptors for each shell class
- Verify bundle completeness before handoff

Distribution is the **owner of bundle topology**. UAEC assembly is a **member operation** within distribution (Â§11), not the complete bundle.

#### Shell Layer

**Stages** bundles into deployment environments.


| Shell         | Staging outcome                      |
| ------------- | ------------------------------------ |
| Static web    | Bundle embedded in export tree       |
| Expo mobile   | Bundle in application assets         |
| Tauri desktop | Bundle embedded with desktop package |
| CI / test     | Deterministic bundle fixture path    |


Shell may translate layout; Distribution provides the mapping. Shell must not drop required bundle members silently.

### Substrate Consumption Model

```mermaid
flowchart LR
  DIST[Distribution Layer]
  SHELL[Shell staging]
  RES[ResolvedRuntimeBundle]
  SUB[Substrate]
  BE[Backend]

  DIST --> SHELL --> RES
  RES -->|injected at init| SUB
  BE -->|initialize / execute| SUB
```



Substrate receives `ResolvedRuntimeBundle` â€” not:

- CDN URLs
- `/assets/` or `/artifacts/` path strings
- Expo asset module paths
- `process.env.EXPO_PUBLIC_*` artifact overrides (certified release)
- Repository root walk fallbacks

Development shells may use relaxed resolution **only** under explicit dev policy. Dev convenience must not define release architecture (Â§8).

---

## 8. Shell Requirements

Shell requirements formalize what OBS-3A discovered. Certified and development shells have different obligations.

### Certified Shell Matrix


| Shell class                  | Bundle completeness           | Network                          | Witness enforcement                     |
| ---------------------------- | ----------------------------- | -------------------------------- | --------------------------------------- |
| **Web release**              | Entire bundle local in export | No ambient network for execution | `release.lock` + bundle manifest        |
| **Expo mobile (*`*wasm`**)** | Entire bundle in app assets   | No ambient network for execution | Bundle manifest + mobile witness policy |
| **Tauri desktop**            | Bundle embedded with package  | No ambient network for execution | `release.lock` + TER + FPR parity       |
| **CI / test**                | Deterministic fixture bundle  | Local only                       | Manifest + artifact witnesses           |


### Development Shell Policy


| Shell class                    | Policy                                                                                              |
| ------------------------------ | --------------------------------------------------------------------------------------------------- |
| **Metro dev**                  | May serve partial bundle via dev host; may use CDN for Pyodide **only** under explicit dev mode     |
| `EXPO_PUBLIC_RUNTIME_MODE=dev` | HTTP transport to FastAPI; not a Runtime Bundle consumer                                            |
| **Node tests**                 | May bypass distribution (repo walk, `node_modules`) â€” test infrastructure, not release architecture |


**Invariant:** Development exceptions are **opt-in and labeled**. They must not appear as defaults in certified bundle manifests or release staging scripts.

### OBS-3A Gap â†’ OBS-3B Requirement Mapping


| OBS-3A finding                            | OBS-3B requirement                                    |
| ----------------------------------------- | ----------------------------------------------------- |
| `cosmology_bundle.zip` not in Expo assets | Expo mobile: full bundle in assets                    |
| Pyodide CDN default                       | All certified shells: Pyodide in bundle               |
| Metro serves `/assets/`* only             | Dev: documented partial host; Release: not applicable |
| UAEC missing Pyodide                      | Runtime Bundle superset of UAEC                       |
| `aevara_state` / `wasmManifest` drift     | Bundle manifest binds aligned witnesses               |


### Offline Completeness (certified)

For certified offline release, the staged bundle must contain **every** dependency required for:

- All `calendar.`* routed operations (WASM + embedded scientific data)
- All `cosmology.*` routed operations (Pyodide interpreter + cosmology zip)
- Provenance verification without network

Aligns with OBS-1B **S9** (no ambient network for substrate bootstrap in release/offline shells). OBS-3B **S19** restates this at the bundle level.

---

## 9. Engine Package Model

### Definition

An **Engine Package** is a versioned, witness-bound unit containing:

1. **Engine artifacts** (binary / interpreter)
2. **Scientific packages** (mounted or embedded)
3. **Package-level metadata and witnesses**

Engines are **replaceable** behind stable backend adapters. Runtime backend architecture is unchanged.

### Current Engine Packages (design)

#### Calendar Engine Package


| Component                 | Type                                                     |
| ------------------------- | -------------------------------------------------------- |
| `engine.wasm`             | Engine artifact                                          |
| `artifact_pack.json`      | Scientific (embedded in WASM; provenance copy in bundle) |
| `wasmManifest.json`       | Metadata                                                 |
| Freeze / aevara witnesses | Witness artifacts                                        |



| Backend           | Substrate                                |
| ----------------- | ---------------------------------------- |
| `calendarBackend` | WASM substrate (`instantiateWasmEngine`) |


#### Cosmology Engine Package


| Component                      | Type                 |
| ------------------------------ | -------------------- |
| Pyodide runtime files          | Substrate dependency |
| `cosmology_bundle.zip`         | Scientific package   |
| Cosmology + Pyodide provenance | Witness artifacts    |



| Backend            | Substrate                                   |
| ------------------ | ------------------------------------------- |
| `cosmologyBackend` | Pyodide substrate (`getCosmologySubstrate`) |


### Future Engine Packages (design)


| Backend    | Engine                  | Substrate             | Scientific package |
| ---------- | ----------------------- | --------------------- | ------------------ |
| ML         | ONNX / native inference | ONNX substrate        | Model weights      |
| Simulation | Native compute          | Native Rust substrate | Simulation kernels |


Adding an engine package requires:

- New backend adapter (Runtime registry)
- New substrate implementation
- New build + distribution pipeline members
- Bundle manifest schema extension (backward-compatible)

Adding an engine package must **not** require:

- Runtime 2.0 ABI changes
- Observatory changes
- COSMOLOGY semantic changes

---

## 10. Pyodide as a First-Class Runtime Dependency

### The Transition


|                    | Current (OBS-3A reality)           | Target (OBS-3B)                      |
| ------------------ | ---------------------------------- | ------------------------------------ |
| **Classification** | External loader dependency         | Versioned engine runtime package     |
| **Source**         | jsDelivr CDN default               | Locally staged bundle member         |
| **Version**        | Convention (`0.27.7` in npm + CDN) | Pinned, witnessed, manifest-declared |
| **Provenance**     | None                               | SHA records + bundle witness         |
| **Distribution**   | Not in UAEC or Expo mirror         | Cosmology Engine Package member      |
| **Substrate**      | Discovers `PYODIDE_INDEX_URL`      | Receives resolved interpreter handle |


### Required Properties (certified release)

Pyodide runtime in a certified Runtime Bundle **must** have:


| Property              | Requirement                                                       |
| --------------------- | ----------------------------------------------------------------- |
| **Version pin**       | Exact Pyodide release (e.g. `0.27.7`) in manifest                 |
| **Local staging**     | All loader files in bundle â€” no CDN                               |
| **Hash tracking**     | Per-file SHA256 in witness records                                |
| **Provenance record** | Build-emitted witness (equivalent to cosmology bundle provenance) |
| **Bundle membership** | Listed under `engines.cosmology.interpreter`                      |
| **Certification**     | Verified in OBS-3E offline certification suite                    |


### Architectural Statement

> **Pyodide is not special-case infrastructure.**

It is the **cosmology engine interpreter** â€” the same class of artifact as `engine.wasm` is for calendar. The substrate implementation (OBS-2) remains unchanged in **interface**; OBS-3D changes **how the interpreter is located** â€” from discovery to resolved bundle consumption.

### Bundle Members (conceptual)

```
engines/cosmology/pyodide/
  pyodide.js          â† loader entry
  pyodide.wasm        â† interpreter binary
  stdlib/             â† Python standard library data
  wheels/             â† pre-built packages required by COSMOLOGY mount
```

Exact wheel set is a **build decision** derived from COSMOLOGY import analysis (OBS-3C). OBS-3B requires they exist in the bundle â€” not which wheels.

---

## 11. UAEC Relationship

### Question

Does UAEC become the Runtime Bundle, or does the Runtime Bundle contain UAEC?

### Decision: Option B

```
Runtime Bundle
 â”‚
 â”œâ”€â”€ UAEC Calendar Package      â† existing UAEC v3.0-crystallized members
 â”‚
 â””â”€â”€ Cosmology Engine Package   â† Pyodide runtime + cosmology_bundle.zip
```


| Construct          | Role                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------ |
| **UAEC**           | Artifact assembly format for **calendar unified artifacts** â€” remains `orae-uaec/v1` |
| **Runtime Bundle** | Complete executable distribution abstraction â€” **superset** of UAEC                  |


UAEC continues to own:

- `engine.wasm`, `wasmManifest.json`, `aevara_state.json`, `artifact_pack.json` assembly
- `uaec_manifest.json` SHA index for calendar package members
- Mirror validation for calendar artifacts

Runtime Bundle adds:

- Cosmology Engine Package (Pyodide + cosmology zip)
- Top-level `Runtime Bundle Manifest` binding UAEC + cosmology package + cross-engine witnesses
- Shell completeness requirements UAEC does not express today

### Non-Goals for OBS-3B

- Redesign UAEC schema implementation
- Retire `assemble_unified_bundle()` or `validate_uaec_export()`
- Merge UAEC manifest into bundle manifest without migration plan (OBS-3C)

UAEC becomes a **member witness container** inside the larger bundle â€” not replaced by it.

---

## 12. Architectural Invariants

Constitutional laws for runtime distribution. Violations require explicit architecture revision â€” not silent implementation drift.

### Substrate & Execution Invariants (OBS-1B â€” unchanged)


| ID      | Law                                                                                                                      |
| ------- | ------------------------------------------------------------------------------------------------------------------------ |
| **S1**  | Runtime never owns scientific computation.                                                                               |
| **S2**  | Substrates never own routing.                                                                                            |
| **S3**  | Observatory never bypasses Runtime.                                                                                      |
| **S4**  | COSMOLOGY never knows about Runtime.                                                                                     |
| **S5**  | Runtime executes contracts; substrates execute engines.                                                                  |
| **S6**  | Scientific packages remain platform-independent.                                                                         |
| **S7**  | Browser, desktop, and mobile targets share identical scientific semantics.                                               |
| **S8**  | Substrate bootstrap is a side effect of routed execution â€” not UI mount or passive observation.                          |
| **S9**  | Release/offline shells must not require ambient network for substrate bootstrap.                                         |
| **S10** | One cosmology backend adapter; one active substrate implementation per shell.                                            |
| **S11** | Substrate lifecycle is owned by the backend adapter; Runtime coordinates adapter lifecycle.                              |
| **S12** | COSMOLOGY is mounted â€” not forked â€” inside the substrate.                                                                |
| **S13** | Application SDK parses envelopes; substrates return results per backend contract.                                        |
| **S14** | Asset provenance is established at build time; substrates verify or consume provenance â€” they do not invent assets.      |
| **S15** | Observatory presentation errors must not be interpreted as scientific truth failures without contract envelope evidence. |


### Distribution Invariants (OBS-3B â€” new)


| ID      | Law                                                                                                                                                       |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **S16** | **Bundle Boundary Law** â€” Execution substrates must receive resolved runtime bundles. No substrate may infer artifact topology from environment defaults. |
| **S17** | **Artifact Identity Law** â€” Every executable artifact participating in Runtime execution must have a provenance identity.                                 |
| **S18** | **Distribution Ownership Law** â€” Only distribution layers may translate canonical artifacts into shell-specific layouts.                                  |
| **S19** | **Offline Completeness Law** â€” Certified offline releases must contain every dependency required for execution.                                           |
| **S20** | **Bundle Determinism Law** â€” Identical Runtime Bundle inputs must produce identical execution semantics across shells.                                    |


### The Fourth Boundary

OBS-1B established three boundaries: Runtime, Backend, Substrate.

OBS-3B establishes the **Artifact Boundary**:

```
Execution plane:
  COSMOLOGY â†’ Substrate â†’ Backend â†’ Runtime â†’ SDK â†’ Observatory

Distribution plane:
  Build â†’ Distribution â†’ Shell â†’ ResolvedRuntimeBundle â†’ Substrate
```

No crossing between planes except at **ResolvedRuntimeBundle** injection into substrates.

### Dependency Invariant (extended)

```
UI â†’ Application SDK â†’ Runtime Public ABI â†’ Backends â†’ Substrates â†’ Engine Packages â†’ Scientific Packages

Distribution â†’ Shell â†’ ResolvedRuntimeBundle â†— (into Substrates only)
```

Runtime and Observatory never import distribution modules. Distribution never imports Observatory or UI.

---

## 13. Extensibility

### Adding a New Engine

The same model applies to all future execution engines:

```
Runtime
  â†“
Backend (new adapter)
  â†“
Substrate (new implementation)
  â†“
Engine Package (build output)
  â†“
Scientific Package (curated data/code)
```

### Stability Guarantee


| Change                                   | Requires                                             |
| ---------------------------------------- | ---------------------------------------------------- |
| New backend + substrate + engine package | OBS-3C pipeline extension, manifest schema extension |
| Runtime 2.0                              | Only if Tier 1 ABI semantics change                  |
| Observatory changes                      | Only if new presentation contracts needed            |
| COSMOLOGY semantic changes               | Independent of distribution model                    |


### Manifest Extensibility

`RuntimeBundleManifest.engines` is an open map. New engine types add entries without invalidating existing bundles, provided `bundle_version` schema migration rules are followed (OBS-3C).

### Shell Extensibility

New shell classes (e.g. future native shell) declare requirements in Â§8 matrix form. Distribution provides a new staging translation; bundle semantics remain identical (S20).

---

## 14. OBS Roadmap


| Phase      | Name                               | Status            | Delivers                                      |
| ---------- | ---------------------------------- | ----------------- | --------------------------------------------- |
| **OBS-1A** | Observatory Bootstrap Audit        | âœ“ Complete        | Execution reality documented                  |
| **OBS-1B** | Observatory Substrate Architecture | âœ“ Complete        | Substrate design frozen                       |
| **OBS-2**  | Canonical Bootstrap Implementation | âœ“ Complete        | Single substrate path, Metro-safe             |
| **OBS-3A** | Runtime Artifact Audit             | âœ“ Complete        | Distribution reality documented               |
| **OBS-3B** | **Runtime Artifact Specification** | **This document** | Target bundle architecture defined            |
| **OBS-3C** | Distribution Pipeline              | Pending           | Build assembles Runtime Bundle; shell staging |
| **OBS-3D** | Bundle Consumption                 | Pending           | Substrates consume `ResolvedRuntimeBundle`    |
| **OBS-3E** | Offline Certification              | Pending           | Certified shells verified offline end-to-end  |


### OBS-3C Mechanical Targets (from this spec)

- Pyodide staging build step with witness emission
- Runtime Bundle assembly (UAEC calendar package + cosmology engine package)
- `Runtime Bundle Manifest` generation
- Complete Expo mirror (all bundle members)
- Shell staging maps per Â§8

### OBS-3D Mechanical Targets

- `ResolvedRuntimeBundle` type and injection point
- Remove substrate CDN / path defaults in certified modes
- Distribution â†’ substrate handoff (no `PYODIDE_INDEX_URL` default in release)

### OBS-3E Mechanical Targets

- Offline boot certification per shell class
- Bundle witness verification at shell launch
- Corruption / version mismatch detection
- Alignment with `release.lock` and FPR/TER chain

### Related Future Documents (OBS-3C+ â€” not created in OBS-3B)


| Document                                | Purpose                              |
| --------------------------------------- | ------------------------------------ |
| `RUNTIME_DISTRIBUTION_SPECIFICATION.md` | Pipeline: Build â†’ Bundle â†’ Shell     |
| `RUNTIME_BUNDLE_FORMAT.md`              | Normative manifest schema and layout |
| `OFFLINE_RUNTIME_REQUIREMENTS.md`       | Certified shell checklist            |
| `RUNTIME_ASSET_MANIFEST.md`             | Witness schema reference             |


---

## Completion Criteria

OBS-3B is complete when:


| Criterion                                              | Status           |
| ------------------------------------------------------ | ---------------- |
| Runtime Bundle concept formally defined                | âœ“ Â§2             |
| Artifact ownership boundaries explicit                 | âœ“ Â§3             |
| Pyodide elevated to managed runtime dependency         | âœ“ Â§10            |
| Provenance model covers all executable artifacts       | âœ“ Â§6             |
| Distribution separated from substrate responsibilities | âœ“ Â§7, S16â€“S18    |
| OBS-3Câ€“3E have mechanical implementation targets       | âœ“ Â§14            |
| Runtime 1.0 semantics unchanged                        | âœ“ Â§1, throughout |


---

## Cross-References


| Document                                                                                      | Relationship                          |
| --------------------------------------------------------------------------------------------- | ------------------------------------- |
| [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md)                                        | Runtime 1.0 execution (frozen)        |
| [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md)                                          | Runtime principles (frozen)           |
| [OBSERVATORY_SUBSTRATE_ARCHITECTURE.md](../development/OBSERVATORY_SUBSTRATE_ARCHITECTURE.md) | Substrate design (OBS-1B)             |
| [RUNTIME_ARTIFACT_AUDIT.md](../development/RUNTIME_ARTIFACT_AUDIT.md)                         | Current distribution reality (OBS-3A) |
| [OBS_2_IMPLEMENTATION_REPORT.md](../development/OBS_2_IMPLEMENTATION_REPORT.md)               | Substrate implementation baseline     |


---

## Guiding Principle

> Before teaching Orae to ship Pyodide, define what it means for Orae to ship **any** runtime engine.

OBS-3A discovered distribution reality. **OBS-3B defines the Executable Runtime Bundle** so OBS-3Câ€“3E can converge implementation and certification â€” as OBS-2 did for substrate bootstrap.

---

## 5. Runtime Bundle Manifest

### Purpose

The **Runtime Bundle Manifest** (`manifest.json` at bundle root) is the authoritative answer to:

> **What exact universe of computation am I running?**

It is the distribution-plane equivalent of Runtime's `status()` â€” a declarative inventory of everything required for execution, plus witness references for verification.

### Conceptual Schema: `RuntimeBundleManifest`

OBS-3B defines **conceptual fields only**. Implementation schema is OBS-3C.


| Field group           | Purpose                                                      |
| --------------------- | ------------------------------------------------------------ |
| `bundle_version`      | Runtime Bundle format revision                               |
| `runtime_version`     | Certified Runtime compatibility (e.g. `1.0`)                 |
| `bundle_id`           | Unique bundle identity (content-addressed or release-tagged) |
| `engines`             | Inventory of engine packages and their artifact members      |
| `substrates`          | Substrate requirements (interpreter pins, load order)        |
| `scientific_packages` | Scientific package versions and witness refs                 |
| `witnesses`           | References to witness artifacts and expected hashes          |
| `capabilities`        | Declared operation families per engine                       |
| `integrity`           | Bundle-level hash policy                                     |


### Conceptual Example (illustrative only)

```json
{
  "schema": "orae-runtime-bundle/v1",
  "bundle_version": "1.0",
  "runtime_version": "1.0",
  "bundle_id": "<content-address or release tag>",

  "engines": {
    "calendar": {
      "engine_type": "wasm",
      "members": ["engine.wasm", "wasmManifest.json"],
      "scientific_embedded": ["artifact_pack"],
      "witness_refs": ["freeze_lock", "aevara_state"]
    },
    "cosmology": {
      "engine_type": "pyodide",
      "interpreter": {
        "pyodide_version": "0.27.7",
        "members": ["pyodide.js", "pyodide.wasm", "stdlib", "wheels"],
        "witness_refs": ["pyodide_runtime_provenance"]
      },
      "scientific_package": {
        "name": "cosmology_bundle.zip",
        "witness_refs": ["cosmology_bundle_provenance"]
      }
    }
  },

  "substrates": {
    "wasm": { "engine": "calendar" },
    "pyodide": { "engine": "cosmology" }
  },

  "scientific_packages": {
    "cosmology": { "version": "3.0.0", "package": "cosmology_bundle.zip" },
    "calendar": { "version": "calendar_v1-1-1", "embedded_in": "engine.wasm" }
  },

  "witnesses": {
    "bundle_sha256": "<hash of manifest + members>",
    "release_lock_ref": "witnesses/release.lock.json",
    "uaec_manifest_ref": "witnesses/uaec_manifest.json"
  },

  "capabilities": {
    "calendar": ["calendar.*"],
    "cosmology": ["cosmology.*", "state.query"]
  }
}
```

### Manifest Invariants

1. **Completeness:** Every artifact required for certified execution on the target shell class is listed.
2. **Witness linkage:** Every listed member has a witness reference or embedded hash.
3. **No ambient dependencies:** CDN URLs, npm package names, and repository paths must not appear as release defaults in the manifest.
4. **Runtime readability:** Runtime does not parse the manifest for routing. Manifest is for distribution, certification, and substrate resolution.

---

## 6. Provenance & Witness Chain

### Immutable Chain

Provenance flows in one direction. No layer may skip witness binding.

```
Source
  â†“
Build
  â†“
Artifact
  â†“
Runtime Bundle
  â†“
Distribution
  â†“
Shell
  â†“
Execution
```

Every transition has a witness. Certification verifies the chain end-to-end.

### Per-Engine Chains (target)

#### COSMOLOGY scientific package

```
COSMOLOGY/**/*.py (source)
      â†“  build_cosmology_bundle
cosmology_bundle.zip
      â†“  bundle assembly
Runtime Bundle Manifest (scientific_packages.cosmology)
      â†“  release certification
release.lock / bundle witness
      â†“  shell staging
ResolvedRuntimeBundle â†’ Pyodide substrate mount
```

#### WASM calendar engine

```
wasm/ Rust source + calendar artifact
      â†“  build_wasm_engine
engine.wasm (+ embedded artifact_pack)
      â†“  freeze lock + aevara_state
UAEC Calendar Package witnesses
      â†“  bundle assembly
Runtime Bundle Manifest (engines.calendar)
      â†“  distribution
ResolvedRuntimeBundle â†’ WASM substrate load
```

#### Pyodide interpreter (architectural addition)

```
pyodide@<version> (pinned upstream)
      â†“  build: stage + hash + witness
Pyodide Engine Package (pyodide.js, pyodide.wasm, stdlib, wheels)
      â†“  bundle assembly
Runtime Bundle Manifest (engines.cosmology.interpreter)
      â†“  certification
bundle witness + release.lock
      â†“  distribution
ResolvedRuntimeBundle â†’ Pyodide substrate bootstrap
```

**Architectural change from OBS-3A:** Pyodide runtime must receive **equivalent provenance treatment** to `engine.wasm`. Today it is unmanaged and CDN-dependent; the target treats it as a versioned, hashed, witnessed engine package member.

### Witness Layer Responsibilities


| Layer             | Witness responsibility                                                        |
| ----------------- | ----------------------------------------------------------------------------- |
| **Build**         | Per-artifact SHA, freeze locks, cosmology provenance, Pyodide pin witness     |
| **Distribution**  | Bundle manifest hash, UAEC member alignment, cross-artifact version links     |
| **Shell**         | Staged copy matches bundle witness (post-mirror verification)                 |
| **Certification** | `release.lock`, FPR/TER parity, offline completeness (OBS-3E)                 |
| **Substrate**     | Verify witness before first execute (optional policy); never invent witnesses |


### Identity Relationships (required)


| Relationship                                      | Must hold in certified bundle |
| ------------------------------------------------- | ----------------------------- |
| `engine.wasm` SHA â†” freeze lock                   | Yes                           |
| `wasmManifest` â†” `aevara_state` WASM SHA          | Yes                           |
| `cosmology_bundle.zip` SHA â†” cosmology provenance | Yes                           |
| Pyodide version â†” staged files SHA                | Yes (new requirement)         |
| Bundle manifest â†” all member SHAs                 | Yes                           |
| `release.lock` â†” bundle + shell tree              | Yes (release class shells)    |


---

## 7. Distribution Architecture

### Three-Layer Model

#### Build Layer

**Creates** immutable artifacts from source.

- WASM engine build
- Scientific package curation (cosmology zip, calendar pack)
- Pyodide runtime staging (target: OBS-3C)
- Per-artifact witness emission

Build does **not** decide shell layout. Build outputs canonical artifacts to a build artifact store (today: `dist/artifacts/`).

#### Distribution Layer

**Assembles** Runtime Bundles from build artifacts.

- Collect engine packages, scientific packages, substrate dependencies
- Generate `Runtime Bundle Manifest`
- Bind witnesses
- Emit `ResolvedRuntimeBundle` descriptors for each shell class
- Verify bundle completeness before handoff

Distribution is the **owner of bundle topology**. UAEC assembly is a **member operation** within distribution (Â§11), not the complete bundle.

#### Shell Layer

**Stages** bundles into deployment environments.


| Shell         | Staging outcome                      |
| ------------- | ------------------------------------ |
| Static web    | Bundle embedded in export tree       |
| Expo mobile   | Bundle in application assets         |
| Tauri desktop | Bundle embedded with desktop package |
| CI / test     | Deterministic bundle fixture path    |


Shell may translate layout; Distribution provides the mapping. Shell must not drop required bundle members silently.

### Substrate Consumption Model

```mermaid
flowchart LR
  DIST[Distribution Layer]
  SHELL[Shell staging]
  RES[ResolvedRuntimeBundle]
  SUB[Substrate]
  BE[Backend]

  DIST --> SHELL --> RES
  RES -->|injected at init| SUB
  BE -->|initialize / execute| SUB
```



Substrate receives `ResolvedRuntimeBundle` â€” not:

- CDN URLs
- `/assets/` or `/artifacts/` path strings
- Expo asset module paths
- `process.env.EXPO_PUBLIC_*` artifact overrides (certified release)
- Repository root walk fallbacks

Development shells may use relaxed resolution **only** under explicit dev policy. Dev convenience must not define release architecture (Â§8).

---

## 8. Shell Requirements

Shell requirements formalize what OBS-3A discovered. Certified and development shells have different obligations.

### Certified Shell Matrix


| Shell class              | Bundle completeness           | Network                          | Witness enforcement                     |
| ------------------------ | ----------------------------- | -------------------------------- | --------------------------------------- |
| **Web release**          | Entire bundle local in export | No ambient network for execution | `release.lock` + bundle manifest        |
| **Expo mobile (`wasm`)** | Entire bundle in app assets   | No ambient network for execution | Bundle manifest + mobile witness policy |
| **Tauri desktop**        | Bundle embedded with package  | No ambient network for execution | `release.lock` + TER + FPR parity       |
| **CI / test**            | Deterministic fixture bundle  | Local only                       | Manifest + artifact witnesses           |


### Development Shell Policy


| Shell class                        | Policy                                                                                              |
| ---------------------------------- | --------------------------------------------------------------------------------------------------- |
| **Metro dev**                      | May serve partial bundle via dev host; may use CDN for Pyodide **only** under explicit dev mode     |
| `**EXPO_PUBLIC_RUNTIME_MODE=dev`** | HTTP transport to FastAPI; not a Runtime Bundle consumer                                            |
| **Node tests**                     | May bypass distribution (repo walk, `node_modules`) â€” test infrastructure, not release architecture |


**Invariant:** Development exceptions are **opt-in and labeled**. They must not appear as defaults in certified bundle manifests or release staging scripts.

### OBS-3A Gap â†’ OBS-3B Requirement Mapping


| OBS-3A finding                            | OBS-3B requirement                                    |
| ----------------------------------------- | ----------------------------------------------------- |
| `cosmology_bundle.zip` not in Expo assets | Expo mobile: full bundle in assets                    |
| Pyodide CDN default                       | All certified shells: Pyodide in bundle               |
| Metro serves `/assets/`* only             | Dev: documented partial host; Release: not applicable |
| UAEC missing Pyodide                      | Runtime Bundle superset of UAEC                       |
| `aevara_state` / `wasmManifest` drift     | Bundle manifest binds aligned witnesses               |


### Offline Completeness (certified)

For certified offline release, the staged bundle must contain **every** dependency required for:

- All `calendar.`* routed operations (WASM + embedded scientific data)
- All `cosmology.*` routed operations (Pyodide interpreter + cosmology zip)
- Provenance verification without network

Aligns with OBS-1B **S9** (no ambient network for substrate bootstrap in release/offline shells). OBS-3B **S19** restates this at the bundle level.

---

## 9. Engine Package Model

### Definition

An **Engine Package** is a versioned, witness-bound unit containing:

1. **Engine artifacts** (binary / interpreter)
2. **Scientific packages** (mounted or embedded)
3. **Package-level metadata and witnesses**

Engines are **replaceable** behind stable backend adapters. Runtime backend architecture is unchanged.

### Current Engine Packages (design)

#### Calendar Engine Package


| Component                 | Type                                                     |
| ------------------------- | -------------------------------------------------------- |
| `engine.wasm`             | Engine artifact                                          |
| `artifact_pack.json`      | Scientific (embedded in WASM; provenance copy in bundle) |
| `wasmManifest.json`       | Metadata                                                 |
| Freeze / aevara witnesses | Witness artifacts                                        |



| Backend           | Substrate                                |
| ----------------- | ---------------------------------------- |
| `calendarBackend` | WASM substrate (`instantiateWasmEngine`) |


#### Cosmology Engine Package


| Component                      | Type                 |
| ------------------------------ | -------------------- |
| Pyodide runtime files          | Substrate dependency |
| `cosmology_bundle.zip`         | Scientific package   |
| Cosmology + Pyodide provenance | Witness artifacts    |



| Backend            | Substrate                                   |
| ------------------ | ------------------------------------------- |
| `cosmologyBackend` | Pyodide substrate (`getCosmologySubstrate`) |


### Future Engine Packages (design)


| Backend    | Engine                  | Substrate             | Scientific package |
| ---------- | ----------------------- | --------------------- | ------------------ |
| ML         | ONNX / native inference | ONNX substrate        | Model weights      |
| Simulation | Native compute          | Native Rust substrate | Simulation kernels |


Adding an engine package requires:

- New backend adapter (Runtime registry)
- New substrate implementation
- New build + distribution pipeline members
- Bundle manifest schema extension (backward-compatible)

Adding an engine package must **not** require:

- Runtime 2.0 ABI changes
- Observatory changes
- COSMOLOGY semantic changes

---

## 10. Pyodide as a First-Class Runtime Dependency

### The Transition


|                    | Current (OBS-3A reality)           | Target (OBS-3B)                      |
| ------------------ | ---------------------------------- | ------------------------------------ |
| **Classification** | External loader dependency         | Versioned engine runtime package     |
| **Source**         | jsDelivr CDN default               | Locally staged bundle member         |
| **Version**        | Convention (`0.27.7` in npm + CDN) | Pinned, witnessed, manifest-declared |
| **Provenance**     | None                               | SHA records + bundle witness         |
| **Distribution**   | Not in UAEC or Expo mirror         | Cosmology Engine Package member      |
| **Substrate**      | Discovers `PYODIDE_INDEX_URL`      | Receives resolved interpreter handle |


### Required Properties (certified release)

Pyodide runtime in a certified Runtime Bundle **must** have:


| Property              | Requirement                                                       |
| --------------------- | ----------------------------------------------------------------- |
| **Version pin**       | Exact Pyodide release (e.g. `0.27.7`) in manifest                 |
| **Local staging**     | All loader files in bundle â€” no CDN                               |
| **Hash tracking**     | Per-file SHA256 in witness records                                |
| **Provenance record** | Build-emitted witness (equivalent to cosmology bundle provenance) |
| **Bundle membership** | Listed under `engines.cosmology.interpreter`                      |
| **Certification**     | Verified in OBS-3E offline certification suite                    |


### Architectural Statement

> **Pyodide is not special-case infrastructure.**

It is the **cosmology engine interpreter** â€” the same class of artifact as `engine.wasm` is for calendar. The substrate implementation (OBS-2) remains unchanged in **interface**; OBS-3D changes **how the interpreter is located** â€” from discovery to resolved bundle consumption.

### Bundle Members (conceptual)

```
engines/cosmology/pyodide/
  pyodide.js          â† loader entry
  pyodide.wasm        â† interpreter binary
  stdlib/             â† Python standard library data
  wheels/             â† pre-built packages required by COSMOLOGY mount
```

Exact wheel set is a **build decision** derived from COSMOLOGY import analysis (OBS-3C). OBS-3B requires they exist in the bundle â€” not which wheels.

---

## 11. UAEC Relationship

### Question

Does UAEC become the Runtime Bundle, or does the Runtime Bundle contain UAEC?

### Decision: Option B

```
Runtime Bundle
 â”‚
 â”œâ”€â”€ UAEC Calendar Package      â† existing UAEC v3.0-crystallized members
 â”‚
 â””â”€â”€ Cosmology Engine Package   â† Pyodide runtime + cosmology_bundle.zip
```


| Construct          | Role                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------ |
| **UAEC**           | Artifact assembly format for **calendar unified artifacts** â€” remains `orae-uaec/v1` |
| **Runtime Bundle** | Complete executable distribution abstraction â€” **superset** of UAEC                  |


UAEC continues to own:

- `engine.wasm`, `wasmManifest.json`, `aevara_state.json`, `artifact_pack.json` assembly
- `uaec_manifest.json` SHA index for calendar package members
- Mirror validation for calendar artifacts

Runtime Bundle adds:

- Cosmology Engine Package (Pyodide + cosmology zip)
- Top-level `Runtime Bundle Manifest` binding UAEC + cosmology package + cross-engine witnesses
- Shell completeness requirements UAEC does not express today

### Non-Goals for OBS-3B

- Redesign UAEC schema implementation
- Retire `assemble_unified_bundle()` or `validate_uaec_export()`
- Merge UAEC manifest into bundle manifest without migration plan (OBS-3C)

UAEC becomes a **member witness container** inside the larger bundle â€” not replaced by it.

---

## 12. Architectural Invariants

Constitutional laws for runtime distribution. Violations require explicit architecture revision â€” not silent implementation drift.

### Substrate & Execution Invariants (OBS-1B â€” unchanged)


| ID      | Law                                                                                                                      |
| ------- | ------------------------------------------------------------------------------------------------------------------------ |
| **S1**  | Runtime never owns scientific computation.                                                                               |
| **S2**  | Substrates never own routing.                                                                                            |
| **S3**  | Observatory never bypasses Runtime.                                                                                      |
| **S4**  | COSMOLOGY never knows about Runtime.                                                                                     |
| **S5**  | Runtime executes contracts; substrates execute engines.                                                                  |
| **S6**  | Scientific packages remain platform-independent.                                                                         |
| **S7**  | Browser, desktop, and mobile targets share identical scientific semantics.                                               |
| **S8**  | Substrate bootstrap is a side effect of routed execution â€” not UI mount or passive observation.                          |
| **S9**  | Release/offline shells must not require ambient network for substrate bootstrap.                                         |
| **S10** | One cosmology backend adapter; one active substrate implementation per shell.                                            |
| **S11** | Substrate lifecycle is owned by the backend adapter; Runtime coordinates adapter lifecycle.                              |
| **S12** | COSMOLOGY is mounted â€” not forked â€” inside the substrate.                                                                |
| **S13** | Application SDK parses envelopes; substrates return results per backend contract.                                        |
| **S14** | Asset provenance is established at build time; substrates verify or consume provenance â€” they do not invent assets.      |
| **S15** | Observatory presentation errors must not be interpreted as scientific truth failures without contract envelope evidence. |


### Distribution Invariants (OBS-3B â€” new)


| ID      | Law                                                                                                                                                       |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **S16** | **Bundle Boundary Law** â€” Execution substrates must receive resolved runtime bundles. No substrate may infer artifact topology from environment defaults. |
| **S17** | **Artifact Identity Law** â€” Every executable artifact participating in Runtime execution must have a provenance identity.                                 |
| **S18** | **Distribution Ownership Law** â€” Only distribution layers may translate canonical artifacts into shell-specific layouts.                                  |
| **S19** | **Offline Completeness Law** â€” Certified offline releases must contain every dependency required for execution.                                           |
| **S20** | **Bundle Determinism Law** â€” Identical Runtime Bundle inputs must produce identical execution semantics across shells.                                    |


### The Fourth Boundary

OBS-1B established three boundaries: Runtime, Backend, Substrate.

OBS-3B establishes the **Artifact Boundary**:

```
Execution plane:
  COSMOLOGY â†’ Substrate â†’ Backend â†’ Runtime â†’ SDK â†’ Observatory

Distribution plane:
  Build â†’ Distribution â†’ Shell â†’ ResolvedRuntimeBundle â†’ Substrate
```

No crossing between planes except at **ResolvedRuntimeBundle** injection into substrates.

### Dependency Invariant (extended)

```
UI â†’ Application SDK â†’ Runtime Public ABI â†’ Backends â†’ Substrates â†’ Engine Packages â†’ Scientific Packages

Distribution â†’ Shell â†’ ResolvedRuntimeBundle â†— (into Substrates only)
```

Runtime and Observatory never import distribution modules. Distribution never imports Observatory or UI.

---

## 13. Extensibility

### Adding a New Engine

The same model applies to all future execution engines:

```
Runtime
  â†“
Backend (new adapter)
  â†“
Substrate (new implementation)
  â†“
Engine Package (build output)
  â†“
Scientific Package (curated data/code)
```

### Stability Guarantee


| Change                                   | Requires                                             |
| ---------------------------------------- | ---------------------------------------------------- |
| New backend + substrate + engine package | OBS-3C pipeline extension, manifest schema extension |
| Runtime 2.0                              | Only if Tier 1 ABI semantics change                  |
| Observatory changes                      | Only if new presentation contracts needed            |
| COSMOLOGY semantic changes               | Independent of distribution model                    |


### Manifest Extensibility

`RuntimeBundleManifest.engines` is an open map. New engine types add entries without invalidating existing bundles, provided `bundle_version` schema migration rules are followed (OBS-3C).

### Shell Extensibility

New shell classes (e.g. future native shell) declare requirements in Â§8 matrix form. Distribution provides a new staging translation; bundle semantics remain identical (S20).

---

## 14. OBS Roadmap


| Phase      | Name                               | Status            | Delivers                                      |
| ---------- | ---------------------------------- | ----------------- | --------------------------------------------- |
| **OBS-1A** | Observatory Bootstrap Audit        | âœ“ Complete        | Execution reality documented                  |
| **OBS-1B** | Observatory Substrate Architecture | âœ“ Complete        | Substrate design frozen                       |
| **OBS-2**  | Canonical Bootstrap Implementation | âœ“ Complete        | Single substrate path, Metro-safe             |
| **OBS-3A** | Runtime Artifact Audit             | âœ“ Complete        | Distribution reality documented               |
| **OBS-3B** | **Runtime Artifact Specification** | **This document** | Target bundle architecture defined            |
| **OBS-3C** | Distribution Pipeline              | Pending           | Build assembles Runtime Bundle; shell staging |
| **OBS-3D** | Bundle Consumption                 | Pending           | Substrates consume `ResolvedRuntimeBundle`    |
| **OBS-3E** | Offline Certification              | Pending           | Certified shells verified offline end-to-end  |


### OBS-3C Mechanical Targets (from this spec)

- Pyodide staging build step with witness emission
- Runtime Bundle assembly (UAEC calendar package + cosmology engine package)
- `Runtime Bundle Manifest` generation
- Complete Expo mirror (all bundle members)
- Shell staging maps per Â§8

### OBS-3D Mechanical Targets

- `ResolvedRuntimeBundle` type and injection point
- Remove substrate CDN / path defaults in certified modes
- Distribution â†’ substrate handoff (no `PYODIDE_INDEX_URL` default in release)

### OBS-3E Mechanical Targets

- Offline boot certification per shell class
- Bundle witness verification at shell launch
- Corruption / version mismatch detection
- Alignment with `release.lock` and FPR/TER chain

### Related Future Documents (OBS-3C+ â€” not created in OBS-3B)


| Document                                | Purpose                              |
| --------------------------------------- | ------------------------------------ |
| `RUNTIME_DISTRIBUTION_SPECIFICATION.md` | Pipeline: Build â†’ Bundle â†’ Shell     |
| `RUNTIME_BUNDLE_FORMAT.md`              | Normative manifest schema and layout |
| `OFFLINE_RUNTIME_REQUIREMENTS.md`       | Certified shell checklist            |
| `RUNTIME_ASSET_MANIFEST.md`             | Witness schema reference             |


---

## Completion Criteria

OBS-3B is complete when:


| Criterion                                              | Status           |
| ------------------------------------------------------ | ---------------- |
| Runtime Bundle concept formally defined                | âœ“ Â§2             |
| Artifact ownership boundaries explicit                 | âœ“ Â§3             |
| Pyodide elevated to managed runtime dependency         | âœ“ Â§10            |
| Provenance model covers all executable artifacts       | âœ“ Â§6             |
| Distribution separated from substrate responsibilities | âœ“ Â§7, S16â€“S18    |
| OBS-3Câ€“3E have mechanical implementation targets       | âœ“ Â§14            |
| Runtime 1.0 semantics unchanged                        | âœ“ Â§1, throughout |


---

## Cross-References


| Document                                                                                      | Relationship                          |
| --------------------------------------------------------------------------------------------- | ------------------------------------- |
| [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md)                                        | Runtime 1.0 execution (frozen)        |
| [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md)                                          | Runtime principles (frozen)           |
| [OBSERVATORY_SUBSTRATE_ARCHITECTURE.md](../development/OBSERVATORY_SUBSTRATE_ARCHITECTURE.md) | Substrate design (OBS-1B)             |
| [RUNTIME_ARTIFACT_AUDIT.md](../development/RUNTIME_ARTIFACT_AUDIT.md)                         | Current distribution reality (OBS-3A) |
| [OBS_2_IMPLEMENTATION_REPORT.md](../development/OBS_2_IMPLEMENTATION_REPORT.md)               | Substrate implementation baseline     |


---

## Guiding Principle

> Before teaching Orae to ship Pyodide, define what it means for Orae to ship **any** runtime engine.

OBS-3A discovered distribution reality. **OBS-3B defines the Executable Runtime Bundle** so OBS-3Câ€“3E can converge implementation and certification â€” as OBS-2 did for substrate bootstrap.