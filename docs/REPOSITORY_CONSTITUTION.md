# Orae Aevara — Repository Constitution

**Status:** Frozen topology (Phase 26E.5)  
**Product release:** v1.0.1 · **Engine contract:** v1 · **WASM engine:** 1.0.0 · **Calendar artifact:** `calendar_v1-1-1`

This document is the **governance map** for the repository. It answers: *where does new code belong, who owns each area, and what dependencies are allowed?*

Read [README.md](../README.md) for product overview and quick start. Read [ARCHITECTURE_HISTORY.md](ARCHITECTURE_HISTORY.md) for how the architecture evolved. **Do not treat archived phase docs as operational guidance.**

Structural changes to this map are **deliberate architectural decisions**, not organic growth.

---

## 1. Canonical topology

```
Orae Aevara
│
├── AstroApp/          UI source (Expo / React)
├── frontend/          Static export of AstroApp (desktop/mobile bundles)
├── tauri/             Desktop native shell (Tauri / Rust)
├── mobile/            Mobile release documentation and EAS notes
│
├── engine/            Runtime facade + Contract v1
├── wasm/              WASM compiler target (orae-engine-wasm)
├── api/               Development-only FastAPI reference host
│
├── CALENDAR/          Calendar mathematics and artifact compiler
├── COSMOLOGY/         Astronomical physics engine
├── CALENDAR_UI_GRID_ADAPTER/   UI grid adapter (presentation bridge)
├── DIVINATION/        Future symbolic layer (not on v1.0.1 path)
├── DATA/              Reference coefficients and validation vectors
│
├── release/           Build verification, manifests, certification library
├── scripts/           Developer and CI entrypoints (orchestration only)
├── packaging/         Platform installer assets (Windows, Linux, icons)
│
├── tests/             Verification (pytest)
├── docs/              Active documentation
└── legacy/            Frozen historical archive (never imported in production)
```

Generated or local-only paths (`dist/`, `embedded_python/`, `logs/`, `.venv/`) are **not** part of the governed source tree.

---

## 2. Ownership map

Every top-level directory has **one owner**. The owner approves structural changes and reviews contributions in that area.

| Directory | Owner | One-line purpose |
| --- | --- | --- |
| `engine/` | **Runtime** | Contract v1 execution and runtime routing |
| `wasm/` | **Runtime** | WASM build of the reference engine |
| `release/` | **Release** | Manifests, signatures, certification, installer verification |
| `scripts/` | **Build orchestration** | Thin CLI entrypoints; delegate to `release/` and builders |
| `packaging/` | **Platform packaging** | Installer templates, icons, platform-specific assets |
| `AstroApp/` | **UI** | User-facing presentation; consumes Contract v1 only |
| `frontend/` | **UI** | Built static assets from AstroApp |
| `tauri/` | **UI / Desktop shell** | Native desktop wrapper around static frontend + WASM |
| `mobile/` | **UI / Mobile** | Mobile release docs and EAS workflow |
| `api/` | **Development** | FastAPI reference host (dev mode only) |
| `CALENDAR/` | **Calendar** | Calendar structure, artifact compilation, registry |
| `COSMOLOGY/` | **Astronomy** | Ephemeris, frames, live cosmology state |
| `CALENDAR_UI_GRID_ADAPTER/` | **Calendar / UI bridge** | Grid layout adapter between calendar data and UI |
| `DIVINATION/` | **Future product** | Symbolic layer (skeleton; not production v1.0.1) |
| `DATA/` | **Reference data** | Coefficients, Horizons vectors, audit JSON paths |
| `tests/` | **Verification** | Pytest suites and contract vectors |
| `docs/` | **Documentation** | Active engineering and scientific docs |
| `legacy/` | **Frozen archive** | Historical code, audits, obsolete tooling — never production |

---

## 3. Directory charter

### `engine/` — Runtime

**Purpose:** Single runtime abstraction layer. All production computation reaches COSMOLOGY and CALENDAR **only** through Engine Contract v1 (`engine.query` / `engine.wasm`).

| Allowed | Forbidden |
| --- | --- |
| Contract routing (`contract_v1.py`, `query.py`) | UI components |
| Runtime selection (dev / release / wasm) | Packaging or installer logic |
| Serializers and adapters | Direct HTTP servers |
| Entrypoint guards and version constants | Release certification |
| Facade modules (`engine/calendar.py`, `engine/cosmology.py`) | Duplicated verification |

**Canonical entrypoints:** `python -m engine.query` (dev/reference), bundled `engine.wasm` (production).

**Spec:** [engine/ENGINE_CONTRACT_v1.md](../engine/ENGINE_CONTRACT_v1.md)

---

### `wasm/` — WASM compiler target

**Purpose:** Build `engine.wasm` from the Python reference engine via Pyodide/wasmtime toolchain.

| Allowed | Forbidden |
| --- | --- |
| Rust/Cargo WASM crate (`wasm/src/`) | Application UI |
| Golden replay vectors (`wasm/golden/`) | Release manifest logic |
| WASM build configuration | Platform installers |

**Output:** `dist/wasm/engine.wasm` → staged into AstroApp, frontend, and release trees.

---

### `release/` — Certification library

**Purpose:** **Single source of truth** for build verification, manifest generation, signing, offline seal, installer seal, and certification reports.

| Module | Responsibility |
| --- | --- |
| `manifest_builder.py` | Authoritative release metadata (only builder) |
| `manifest_verify.py` | Manifest, signature, hash, version checks |
| `installer_seal.py` | Sealed desktop installer verification |
| `artifact_scan.py` | Forbidden runtime pattern scanning |
| `offline_seal.py` | Orchestrates platform + scan + manifest checks |
| `certification.py` | **Sole certification authority** — decides `certified` and writes `release_certification.json` |
| `certification_report.py` | Legacy render/delegate shim (no decision logic) |
| `gate_stages.py` | CI stage functions |
| `reproducibility_verify.py` | Reproducibility and manifest stability |

| Allowed | Forbidden |
| --- | --- |
| Reading version constants from `engine/engine_version.py` | Executing engine operations at runtime |
| Hashing and signing artifacts | UI logic |
| Verification dataclasses and reports | Duplicated installer checks outside this package |

**Forbidden:** Importing `engine.cosmology` or `engine.calendar` for computation. Verification reads files and metadata only.

---

### `scripts/` — Orchestration only

**Purpose:** Developer and CI **entrypoints**. No business logic. No duplicated verification.

| Allowed | Forbidden |
| --- | --- |
| Argument parsing and subprocess orchestration | Astronomical algorithms |
| Calling `release/` verification functions | Copy-pasted seal/manifest logic |
| Platform build sequencing | New certification implementations |
| Delegating to `build_release_all.py` | Embedding Python engine in production paths |

**Rule:** If logic verifies, manifests, or certifies → it belongs in `release/`, and the script imports it.

**Active verification scripts:** `verify_release_offline_seal.py`, `verify_release_reproducibility.py`, `verify_documentation_sync.py`, `verify_android_offline_mode.py`, `ci_release_gate.py`.

**Developer launcher wrappers:** `scripts/launchers/` (see §10).

**Obsolete scripts** live under `legacy/tools/` (embedded Python era).

---

### `packaging/` — Platform packaging assets

**Purpose:** Installer templates, icons, Inno Setup sources, Linux AppImage metadata — **not** authoritative release manifests.

| Allowed | Forbidden |
| --- | --- |
| Windows Inno Setup (`.iss`), C# launcher sources | Authoritative `runtime_manifest.json` (archived) |
| Linux AppImage templates and desktop files | Engine implementation |
| Build wrapper shell scripts (one canonical per platform) | Duplicated verification |
| Sealed installer launcher templates (`launchers/`) | Application runtime code |
| Icons and platform-specific resources | |

**Authoritative manifests:** `release/manifest_builder.py` → `dist/release_manifest.json` and versioned `dist/release/v*/manifest.json`.

See [packaging/README.md](../packaging/README.md).

---

### `AstroApp/` — User interface

**Purpose:** Expo/React UI. **Pure renderer** — never computes astronomical state or calendar structure.

| Allowed | Forbidden |
| --- | --- |
| Contract v1 client (`createWasmMobileEngine`, dev HTTP transport) | Importing `COSMOLOGY` or `CALENDAR` |
| Presentation components and navigation | Calling `python -m engine.query` in production |
| WASM loader and static export config | Divination logic (future: separate layer) |
| Dev-only FastAPI transport (gated by runtime mode) | Embedded Python native bridges |

**Production path:** UI → `engine.wasm` → Contract v1.

---

### `frontend/` — Static UI export

**Purpose:** Output of `scripts/build_static_frontend.py`. Bundled into Tauri installers and release trees.

| Allowed | Forbidden |
| --- | --- |
| Generated `dist/index.html`, JS, CSS, WASM assets | Hand-edited production bundles |
| Staged `engine.wasm` under `assets/wasm/` | Source-of-truth application logic |

**Source of truth for UI code:** `AstroApp/`. Rebuild rather than edit `frontend/dist/` directly.

---

### `tauri/` — Desktop shell

**Purpose:** Tauri/Rust native binary that loads `frontend/dist/` and WASM. No Python subprocess in production.

| Allowed | Forbidden |
| --- | --- |
| Window management, asset paths | Spawning Python or FastAPI |
| Release-mode environment flags | Engine computation in Rust |
| Build configuration (`src-tauri/`) | npm/cargo at end-user runtime |

---

### `api/` — Development reference host

**Purpose:** FastAPI server for **development and parity testing only**. Never ships in sealed production installers.

| Allowed | Forbidden |
| --- | --- |
| HTTP routes delegating to `engine.query` | Production release dependencies |
| Static mount of dev frontend | Packaging or certification logic |
| CORS and dev tooling | End-user runtime path |

---

### `CALENDAR/` — Calendar mathematics

**Purpose:** Structure compiler — events → cycles → panels → certified artifact.

| Allowed | Forbidden |
| --- | --- |
| Versioned calendar logic and artifact compilation | UI components |
| Registry and provider interfaces | Direct AstroApp imports |
| `_archive/` for prior calendar versions | Mutating certified `calendar_v1-1-1` artifact |

**Frozen artifact:** `calendar_v1-1-1` (see §6). Future calendar versions are **new artifacts** (`calendar_v2-*`), not in-place edits.

---

### `COSMOLOGY/` — Astronomical physics

**Purpose:** VSOP87B, ELP lunar theory, frames, live cosmology state. Physics-derived truth layer.

| Allowed | Forbidden |
| --- | --- |
| Ephemeris backends and validation | UI or calendar presentation |
| Deterministic state computation | Importing AstroApp |
| Scientific documentation | Release tooling |

**Status:** Scientifically frozen for v1.0.1 validated range. See [COSMOLOGY/README.md](../COSMOLOGY/README.md) and [COSMOLOGY_VALIDATED_RANGE.md](COSMOLOGY_VALIDATED_RANGE.md).

---

### `CALENDAR_UI_GRID_ADAPTER/` — UI grid bridge

**Purpose:** Adapter between calendar panel data and UI grid layout concerns.

| Allowed | Forbidden |
| --- | --- |
| Grid mapping and layout helpers | Astronomical computation |
| Presentation-adjacent transforms | Bypassing Engine Contract |

---

### `DIVINATION/` — Future symbolic layer

**Purpose:** Placeholder for future divination/symbolic features. **Not on the v1.0.1 production runtime path.**

| Allowed | Forbidden |
| --- | --- |
| Skeleton modules and design notes | Production engine or UI wiring without explicit phase approval |

---

### `DATA/` — Reference data

**Purpose:** Ephemeris coefficients, Horizons validation vectors, audit JSON path resolution.

| Allowed | Forbidden |
| --- | --- |
| Reference files and path helpers (`DATA/paths.py`) | Application logic |
| Validation snapshots | UI code |

Archived audit JSON may live under `legacy/data/audits/` but remain reachable via `DATA/paths.py`.

---

### `tests/` — Verification

**Purpose:** Pytest suites proving contracts, runtime purity, packaging, and scientific invariants.

| Directory | Scope |
| --- | --- |
| `tests/contract/` | Engine Contract v1, WASM vectors |
| `tests/runtime/` | Production routing, offline guarantees |
| `tests/release/` | Installer seal, offline seal, certification |
| `tests/historical/` | Superseded layout tests (archived behavior) |
| `tests/test_calendar_*` | Calendar science (migrate to `tests/calendar/` over time) |
| `tests/test_cosmology_*` | Cosmology science (migrate to `tests/cosmology/` over time) |

| Allowed | Forbidden |
| --- | --- |
| Assertions on public contracts and artifacts | Defining new verification authority (use `release/`) |
| Golden replays and parity tests | Production runtime code |

See [tests/README.md](../tests/README.md).

---

### `docs/` — Active documentation

**Purpose:** Current-facing engineering and scientific documentation.

| Allowed | Forbidden |
| --- | --- |
| Build pipeline, release checklist, architecture history | Stale production instructions (→ `docs/archive/`) |
| Scientific status and validated ranges | Duplicating the constitution without updating it |
| This constitution | Phase implementation reports for shipped phases |

**Active set (v1.0.1):**

| Document | Path |
| --- | --- |
| README | `README.md` |
| First run | `README_FIRST_RUN.md` |
| **Repository constitution** | `docs/REPOSITORY_CONSTITUTION.md` |
| Architecture timeline | `docs/ARCHITECTURE_HISTORY.md` |
| Build pipeline | `docs/ORAE_AEVARA_BUILD_PIPELINE.md` |
| Release checklist | `docs/ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md` |
| Engine contract spec | `engine/ENGINE_CONTRACT_v1.md` |
| Tauri | `tauri/README_TAURI.md` |
| Mobile | `mobile/README.md` |

Historical phase reports: `docs/archive/`.

---

### `legacy/` — Frozen archive

**Purpose:** Historical code, audits, obsolete tooling, superseded packaging. **Never imported by production runtime.**

| Path | Contents |
| --- | --- |
| `legacy/docs/` | Phase and audit markdown (pre-18B relocations) |
| `legacy/tools/` | Embedded Python builders and FastAPI-era verifiers |
| `legacy/packaging/` | Historical `runtime_manifest.json` |
| `legacy/artifacts/` | Prior calendar bundles |
| `legacy/astroapp/` | Archived UI experiments |

| Allowed | Forbidden |
| --- | --- |
| Read-only reference and forensic study | New production dependencies |
| Extending archive with newly obsolete assets | Import from production code paths |

---

## 4. Dependency rules

Allowed dependency direction (higher layers may depend on lower; not the reverse):

```mermaid
flowchart TB
    subgraph presentation [Presentation]
        AstroApp
        frontend
        tauri
        mobile
    end

    subgraph devonly [Development only]
        api
    end

    subgraph runtime [Runtime]
        engine
        wasm
    end

    subgraph science [Science]
        CALENDAR
        COSMOLOGY
    end

    subgraph infra [Infrastructure]
        release
        scripts
        packaging
        tests
        docs
        legacy
    end

    DATA

    AstroApp --> engine
    frontend --> AstroApp
    tauri --> frontend
    api --> engine
    engine --> CALENDAR
    engine --> COSMOLOGY
    CALENDAR --> COSMOLOGY
    CALENDAR --> DATA
    COSMOLOGY --> DATA
    scripts --> release
    scripts --> packaging
    release --> engine
    release -.->|version constants only| engine
    tests --> engine
    tests --> release
    tests --> CALENDAR
    tests --> COSMOLOGY
```

**Legend:** Solid arrows = allowed imports/calls. Dotted = metadata/version reads only, **not** runtime execution.

### Explicitly forbidden

| From | To | Reason |
| --- | --- | --- |
| `CALENDAR/` | `AstroApp/` | Presentation must not pull calendar into UI package |
| `COSMOLOGY/` | `AstroApp/` | UI consumes Contract v1, not raw physics |
| `COSMOLOGY/` | `CALENDAR/` presentation layers | Semantic separation (see ARCHITECTURE_LOCK) |
| `AstroApp/` | `COSMOLOGY/` or `CALENDAR/` | All state via Contract v1 |
| `release/` | `engine` runtime execution | Certification verifies artifacts; does not compute |
| `scripts/` | Business logic duplication | Delegate to `engine/`, `release/`, or builders |
| Production UI | `api/` | Dev-only server |
| Any production path | `legacy/` | Archive is read-only history |
| `engine/` (release mode) | Direct `COSMOLOGY`/`CALENDAR` bypass | Blocked by `entrypoint_guard.py` outside query context |

---

## 5. Repository growth rules

When adding new work, use this table **before** creating files:

| Need | Location | Notes |
| --- | --- | --- |
| New runtime transport or contract op | `engine/` + update `ENGINE_CONTRACT_v1.md` | Contract changes require version bump policy |
| New WASM surface | `wasm/` + golden vectors in `tests/contract/` | Never mutate WASM 1.0.0 behavior |
| New astronomical algorithm | `COSMOLOGY/` | Stay within validated range or extend with new validation |
| New calendar version | `CALENDAR/` + new artifact ID | Do not edit `calendar_v1-1-1` |
| New UI screen or component | `AstroApp/` | Consume Contract v1 only |
| New desktop shell behavior | `tauri/` | WASM-only in release |
| New installer verification | `release/` | Single implementation; script wraps it |
| New release pipeline step | `scripts/` | Orchestration only |
| New platform installer asset | `packaging/` | One canonical wrapper per platform |
| New certification output | `release/certification.py` | Sole authority |
| New pytest for release gate | `tests/release/` or `tests/runtime/` | Update `ci_release_gate.py` paths |
| New engineering doc | `docs/` | Archive superseded docs to `docs/archive/` |
| Obsolete script or experiment | `legacy/` | Move, do not delete if historically valuable |
| Reference coefficient or vector | `DATA/` | Document provenance |
| Shell/batch entrypoint (`.bat` / `.sh`) | See **§10** | Never build logic; not persistent at repo root |

**Anti-pattern:** `miscellaneous.py`, `helpers_v2.py`, or verification logic in `scripts/` — if it does not fit the table, discuss a constitution amendment first.

---

## 6. Frozen specifications

These areas are **frozen** for v1.0.1. Future work creates **new versions**, not in-place mutation.

### Engine Contract v1

| Field | Value |
| --- | --- |
| **Frozen at** | Contract v1 |
| **Spec** | `engine/ENGINE_CONTRACT_v1.md` |
| **Constant** | `ENGINE_CONTRACT_VERSION = "v1"` |

Future public API changes → **Contract v2**. Never modify v1 operation semantics in place.

### WASM engine

| Field | Value |
| --- | --- |
| **Frozen at** | WASM 1.0.0 |
| **Constant** | `WASM_ENGINE_VERSION = "1.0.0"` |
| **Artifact** | `dist/wasm/engine.wasm` |

Future WASM modules → new version identifiers. Golden replay must pass for existing vectors.

### Calendar artifact

| Field | Value |
| --- | --- |
| **Frozen at** | `calendar_v1-1-1` |
| **Constant** | `CERTIFIED_ARTIFACT_ID` |

Future calendar releases → `calendar_v2-*` (new artifact, new compilation). Do not mutate the certified v1-1-1 bundle.

### COSMOLOGY

| Field | Value |
| --- | --- |
| **Status** | Scientifically frozen for documented validated range |
| **Reference** | `COSMOLOGY_VALIDATED_RANGE.md`, `RELEASE_FROZEN = True` |

Extensions beyond validated range require new validation artifacts and explicit phase approval.

### Release reproducibility

| Field | Value |
| --- | --- |
| **Lock** | `release/reproducibility_lock.py` |
| **Gate** | `scripts/ci_release_gate.py` |

Manifest rebuild stability and forbidden engine imports are enforced in CI.

---

## 7. Repository lifecycle

Every subsystem eventually reaches **Frozen** or **Archive**. Nothing stays experimental indefinitely.

```
Research / design
        ↓
Implementation (feature branch, phase doc)
        ↓
Testing (pytest, parity, golden replay)
        ↓
Certification (release gate, offline seal, signed manifest)
        ↓
Frozen (constitution §6 — versioned, immutable)
        ↓
Archive (legacy/ or docs/archive/ — historical reference only)
```

| Stage | Meaning | Example |
| --- | --- | --- |
| **Research** | Exploratory; may live in branch or `legacy/scratch/` | Divination skeleton |
| **Implementation** | Active code on production path | Universal WASM (26C) |
| **Testing** | Covered by pytest and/or release gate | Installer seal tests |
| **Certification** | Passes `ci_release_gate.py` | v1.0.1 release tree |
| **Frozen** | Version locked; changes require new version ID | Contract v1, calendar_v1-1-1 |
| **Archive** | Moved to `legacy/` or `docs/archive/` | Embedded Python builders |

---

## 8. Production vs development paths

| Mode | UI | Engine | Server |
| --- | --- | --- | --- |
| **Production** | Tauri / Expo + static export | `engine.wasm` | None |
| **Development** | Expo / browser / Tauri dev | Python `engine.query` via FastAPI | `api/` optional |

Production paths must never require: Poetry, Node.js, Rust, Python subprocess, localhost HTTP, or network access.

---

## 9. Amending this constitution

1. Propose the structural change with rationale (issue or phase doc).
2. Update **this file** and any affected active docs (`BUILD_PIPELINE`, `RELEASE_CHECKLIST`).
3. Run `scripts/verify_documentation_sync.py` and `scripts/ci_release_gate.py --skip-build`.
4. Do not amend frozen specs (§6) without a version bump plan.

---

## 10. Root entrypoint scripts (`.bat` / `.sh`)

Root-level shell and batch files are **entrypoint adapters only**, not build logic or runtime orchestration.

### Classification

| Type | Canonical location | Purpose |
| --- | --- | --- |
| End-user / sealed installer launchers | `packaging/launchers/` | Single-click entrypoints copied into install bundles (`OraeAevara.bat`, `OraeAevara.sh`, release Tauri smoke launcher) |
| Developer convenience scripts | `scripts/launchers/` | Poetry/npm/python dev wrappers; not shipped to end users |
| Legacy or pre–Phase 26 entrypoints | `legacy/launchers/` | Historical bootstrap artifacts (read-only archive) |

### Allowed at repository root (transitional only)

Until installer UX is fully standardized, thin forwarders may remain at root **only** if they delegate to a canonical path with no build logic. Prefer documenting `scripts/launchers/` paths in README instead.

### Forbidden at repository root

- Scripts calling `npm`, `python`, `poetry`, or dev servers as persistent launcher logic
- Build orchestration duplicated from `scripts/`
- FastAPI or localhost startup wrappers
- Duplication of `scripts/` functionality beyond one-line delegation

### Migration expectation

Root entrypoint scripts are **transitional**. New launcher work belongs under `packaging/launchers/` or `scripts/launchers/`. The repository root must not accumulate persistent launcher logic after installer sealing is complete.

---

## 12. Release publication boundary (Phase 27C)

Published release artifacts are **deterministic, externally reproducible bundles**. Only the inputs and paths below may influence a published release context.

### Source-of-truth boundary (allowed)

| Path | Role |
| --- | --- |
| `engine/` | Contract v1 only |
| `wasm/` | WASM build inputs |
| `CALENDAR/` / `COSMOLOGY/` | Frozen science artifacts |
| `release/` | Manifest, certification, reproducibility authority |
| `packaging/` | Installer assets only (not runtime logic) |
| `scripts/build_release_all.py` | Master build orchestrator |
| `scripts/stage_release_tree.py` | Unified release tree staging |
| `scripts/ci_release_gate.py` | CI gate orchestration |
| `tests/` | Filtered runtime + release verification only |

### Forbidden in published artifact context

| Path / pattern | Reason |
| --- | --- |
| `legacy/` | Historical archive |
| `scripts/launchers/` | Dev-only entrypoints |
| `api/` | FastAPI dev server |
| `embedded_python/` | Pre-WASM runtime |
| `packaging/runtime_manifest.json` | Superseded manifest (use `release/manifest_builder.py`) |
| Localhost / FastAPI references in staged tree | Offline seal violation |

### Publication artifact model

Versioned bundle: `dist/release/v<version>/`

| Artifact | Authority |
| --- | --- |
| `manifest.json` | `release/manifest_builder.py` |
| `release_certification.json` | `release/certification.py` |
| `reproducibility_lock.json` | `release/artifact_contract.py` |
| `metadata/release_artifact.json` | Publication metadata contract |
| `wasm/engine.wasm` | WASM build output |
| Platform dirs (`windows/`, `linux/`, `desktop-tauri/`, `android/`, `ios/`) | Platform builders |

Staging MUST flow: `build_release_all.py` → `stage_release_tree.py` → `ci_release_gate.py` → `certification.py` → `artifact_contract.py`.

### Freeze rule (post-publish)

Once `v1.0.1` is published to GitHub, that release tree is **immutable**. Patches require `v1.0.2` or `v2.0.0` with explicit contract/WASM/calendar version bumps as needed.

### Dry-run simulation

`scripts/dry_run_github_release.py` simulates the full publish pipeline without pushing tags or creating GitHub releases. External identity (org, signing, release ownership) is reported as `pending_external_auth_setup` and does not block engineering dry-runs.

**Configured identity references (authorship setup — not authentication):**

| Role | Value |
| --- | --- |
| GitHub username (publish reference) | `looprooter` |
| Git commit author | `rootlooper <rootlooper@proton.me>` |
| Poetry / Python package author | `Owen Archaea` |

GitHub login, signing keys, and `gh` authentication remain operator setup outside the repository.

---

## 13. Related documents

| Topic | Document |
| --- | --- |
| Product overview | [README.md](../README.md) |
| Architecture evolution | [ARCHITECTURE_HISTORY.md](ARCHITECTURE_HISTORY.md) |
| Presentation boundary | [ARCHITECTURE_LOCK.md](ARCHITECTURE_LOCK.md) |
| Build pipeline | [ORAE_AEVARA_BUILD_PIPELINE.md](ORAE_AEVARA_BUILD_PIPELINE.md) |
| Release checklist | [ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md](ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md) |
| Test taxonomy | [tests/README.md](../tests/README.md) |
| Packaging | [packaging/README.md](../packaging/README.md) |
| Legacy archive | [legacy/README.md](../legacy/README.md) |
| Archived phase docs | [docs/archive/README.md](archive/README.md) |

---

*Phase 27C — Release publication boundary. Engineering correctness and publication identity are explicitly separated.*
