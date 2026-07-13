# REL-1D — Release Tree & Evidence Plane Design

| Field | Value |
|-------|-------|
| **Program** | REL-1 — Release Infrastructure 1.0 |
| **Phase** | REL-1D — Release Tree & Evidence Plane Design |
| **Status** | Complete (architecture only) |
| **Authority** | Runtime 1.0 Certified (R-5F) · Calendar 1.0 · COSMOLOGY Frozen |
| **Prerequisites** | REL-0A · REL-0B · REL-1A · REL-1B · REL-1C |
| **Date** | 2026-07-12 |
| **Constraint** | Evidence plane constitution only — no builders, installers, signing, CI, or build changes |

---

## 0. Inherited law

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes certified artifacts.
Platform builders wrap artifacts.
Platform builders never rebuild science.
```

REL-1B defined contracts.  
REL-1C defined operational lifecycle and the Release Snapshot.  
REL-1D defines **where evidence lives**, **what objects exist**, and **who owns each path**.

Historical `contract/release/*` and `contract/installer/*` remain **non-authority**. They are not revived as live emitters.

---

## 1. Evidence Plane philosophy

### Three planes

| Plane | Path | Meaning | Producer |
|-------|------|---------|----------|
| **Artifact** | `dist/artifacts/` (+ `dist/runtime_bundle/`) | **What Orae is** | BUILD_GRAPH (`build_project.py`) |
| **Package** | `dist/packages/` | **How users receive Orae** | Platform builders (REL-2+) |
| **Evidence** | `dist/release/` | **Proof of what happened** | Release Engineering (snapshotter, validators, aggregator, certifier) |

### Separation rules

| Rule | Statement |
|------|-----------|
| Artifacts | Produced only by BUILD_GRAPH |
| Packages | Produced only by REL-2+ builders from a Release Snapshot |
| Evidence | Produced **after** (or at) packaging gates; records and attests |
| Evidence never builds | Evidence tools **must not** emit science artifacts, WASM, Cosmology, or Runtime Bundle |
| Evidence never replaces Runtime cert | Release Certificate ≠ Runtime certification |
| Evidence never owns the graph | Manifests describe; they do not become alternate build authorities |

### Permanent rejections

| Rejected pattern | Reason |
|------------------|--------|
| Release scripts generating science artifacts | Violates single production graph |
| Certificate claiming to replace Runtime certification | Wrong authority plane |
| Manifests directing `build_project.py` rebuilds | Manifests become build authority |
| Mutating FPR / TER / `release.lock` from evidence tools | Rewrites product witnesses |
| Storing science copies under `dist/release/` as “canonical” | Creates dual artifact plane |

---

## 2. Exact `dist/release/` tree design

### Canonical layout (adopted)

```text
dist/
├── artifacts/                         # BUILD_GRAPH (existing)
├── runtime_bundle/                    # BUILD_GRAPH (existing)
├── packages/                          # REL-2+ (future)
│   ├── windows/
│   ├── linux/
│   ├── macos/
│   ├── android/
│   └── ios/
│
└── release/                           # Evidence Plane (this phase defines)
    ├── CURRENT                        # optional pointer file → active release_id or snapshot_id
    │
    ├── snapshots/
    │   └── <snapshot_id>/
    │       ├── snapshot_manifest.json # required
    │       └── README.md              # optional human note (non-authoritative)
    │
    ├── platforms/
    │   ├── windows/
    │   │   └── package_manifest.json  # required when platform packaged
    │   ├── linux/
    │   │   └── package_manifest.json
    │   ├── macos/
    │   │   └── package_manifest.json
    │   ├── android/
    │   │   └── package_manifest.json
    │   └── ios/
    │       └── package_manifest.json
    │
    ├── checksums/
    │   ├── SHA256SUMS                 # flat package digests (required when ≥1 package)
    │   └── SHA256SUMS.meta.json       # optional structured index (paths, roles, snapshot_id)
    │
    ├── manifests/
    │   └── release_manifest.json      # aggregate release description (REL-3)
    │
    ├── certificates/
    │   └── release_certificate.json   # sealed attestation (REL-4)
    │
    └── audit/
        ├── reports/                   # gate reports, validator logs (optional retention)
        └── provenance_index.json      # optional cross-links to witnesses (non-rewriting)
```

### Design decisions vs the sketch

| Choice | Decision | Rationale |
|--------|----------|-----------|
| Snapshot under `snapshots/<id>/` | **Required** | Matches REL-1C; supports multiple historical snapshots without overwrite races |
| Package manifests under `platforms/<os>/` | **Required** when packaged | Keeps evidence next to platform identity; package **bytes** stay in `dist/packages/` |
| Aggregate under `manifests/` | **Required** at Release Gate | Separates per-platform emission from release aggregation |
| Certificate under `certificates/` | **Required** at seal | Distinct from Runtime cert paths under `dist/runtime_certification/` |
| Checksums under `checksums/` | **Required** after packaging | Evidence of package bytes; not artifact authority |
| `audit/` | **Optional** | Useful for CI logs; never authoritative over manifests |
| `CURRENT` pointer | **Optional** | Convenience for tools; must not override sealed IDs in certificate |
| Content-addressed artifact copies inside snapshot dirs | **Deferred** | Prefer references + digests first; copies are an implementation optimization later |

### Directory classification

| Path | Required? | Owner (creator) | Creation phase | Consumers |
|------|-----------|-----------------|----------------|-----------|
| `dist/release/snapshots/<id>/` | Yes (for any release) | Snapshotter | After Artifact Gate | Builders, gates, auditors |
| `…/snapshot_manifest.json` | Yes | Snapshotter | Same | All packaging & cert |
| `dist/release/platforms/<p>/package_manifest.json` | Yes if platform packaged | Platform builder | REL-2 | Packaging Gate, Release Gate |
| `dist/release/checksums/SHA256SUMS` | Yes if ≥1 package | Checksum emitter | After Packaging Gate(s) | Auditors, Distribution |
| `dist/release/checksums/SHA256SUMS.meta.json` | Optional | Checksum emitter | Same | Structured tooling |
| `dist/release/manifests/release_manifest.json` | Yes for multi/complete release | Release aggregator | REL-3 | Certificate, Distribution |
| `dist/release/certificates/release_certificate.json` | Yes for certified ship | Release certifier | REL-4 | Distribution, auditors |
| `dist/release/audit/**` | Optional | Validators / CI | Any post-gate | Humans, CI archives |
| `dist/release/CURRENT` | Optional | Orchestrator | After snapshot or seal | Local tooling only |

### What must not live under `dist/release/`

| Forbidden content | Correct home |
|-------------------|--------------|
| `engine.wasm`, Cosmology zip, Runtime Bundle trees | `dist/artifacts/` / `dist/runtime_bundle/` |
| Installer binaries / AppImages / APK / IPA | `dist/packages/<platform>/` |
| Rewritten FPR / TER / `release.lock` | Stay under artifact paths |
| Runtime certification JSON (source of truth) | `dist/runtime_certification/` (referenced only) |

---

## 3. Evidence object model

### 3.1 Release Snapshot

**Schema name:** `orae.release_snapshot/v1`

**Purpose:** Freeze the artifact instance consumed by packaging.

**Required fields (conceptual):**

| Field | Meaning |
|-------|---------|
| `schema` | `orae.release_snapshot/v1` |
| `snapshot_id` | Stable ID (prefer digest over bound artifact hashes, or UUID + digest binding) |
| `product.name` / `product.version` | Product identity (not architecture version) |
| `source_commit` | Git SHA of the tree used for BUILD_GRAPH |
| `created_at_utc` | Snapshot creation time |
| `artifact_build` | Command / BUILD_GRAPH reference / artifact completion time |
| `core_artifacts[]` | Path + sha256 for calendar WASM, Cosmology, UAEC, Runtime Bundle, frontend, desktop (as applicable) |
| `witnesses` | **References** to `release.lock`, FPR, TER, Cosmology provenance, UAEC/RB manifests |
| `runtime_certification` | Path + status (`PASS` required for certified track) |
| `architecture` | Runtime / Calendar / Cosmology lineage labels |

**Relationships:**

| Related object | Relationship |
|----------------|--------------|
| Artifact hashes | Snapshot **pins** digests; does not recompute science |
| `release.lock` | When desktop present, `product.release_id` / binding **aligns** with `release.lock.release_id` |
| Runtime certification | Snapshot **records** PASS/FAIL/SKIP; does not re-run or replace cert |

**Lifecycle:** Created once after Artifact Gate → immutable → cited by every package → referenced by Release Manifest and Certificate.

**Path:** `dist/release/snapshots/<snapshot_id>/snapshot_manifest.json`

---

### 3.2 Platform Package Manifest

**Schema name:** `orae.platform_package_manifest/v1`

**Purpose:** Answer: *This package came from this snapshot and contains this package.*

**Required fields:**

| Field | Meaning |
|-------|---------|
| `schema` | `orae.platform_package_manifest/v1` |
| `platform` | `windows` \| `linux` \| `macos` \| `android` \| `ios` |
| `package_path` | Relative path under `dist/packages/<platform>/…` |
| `package_sha256` | Digest of the user-facing package file(s) (primary artifact) |
| `derived_from_snapshot_id` | Must equal an existing snapshot |
| `product.version` | Product version at packaging time |
| `architecture` | Runtime / Calendar / Cosmology lineage (copied from snapshot, not invented) |
| `builder.identity` | e.g. `build_windows_release.py` + version/commit of release tooling |
| `created_at_utc` | Packaging completion time |

**Optional fields:** secondary files (`.msi` + portable zip), installer metadata, store channel labels.

**Must not contain:**

| Forbidden | Reason |
|-----------|--------|
| Duplicated full science manifests | Dual authority |
| Rebuilt artifact identities | Builder inventing digests |
| Claims of Runtime certification replacement | Wrong plane |

**Path:** `dist/release/platforms/<platform>/package_manifest.json`  
**Package bytes:** `dist/packages/<platform>/…` only.

---

### 3.3 Release Manifest

**Schema name:** `orae.release_manifest/v1` (REL-1B)

**Where it lives:** `dist/release/manifests/release_manifest.json`

**Who creates it:** Release aggregator (REL-3) — **not** `build_project.py`, **not** individual platform builders alone.

**What it aggregates:**

- Product + architecture identity  
- Snapshot ID + core artifact digest references  
- Witness path references  
- Per-platform status, package path, package hash (from platform manifests)  
- Pointers to checksums + (later) certificate path  

**What it references (does not own):**

- Snapshot under `snapshots/`  
- Platform manifests under `platforms/`  
- Artifact witnesses under `dist/artifacts/` / `dist/runtime_bundle/` / `dist/runtime_certification/`  

**What it does not own:**

- Artifact production  
- Science recalculation  
- Signing keys (REL-1E)  
- Distribution upload actions  

---

### 3.4 Release Certificate

**Schema name:** `orae.release_certificate/v1`

**Path:** `dist/release/certificates/release_certificate.json`

**Proves:**

> This distributed package set corresponds to this certified artifact state (snapshot + digests + gates).

**Does NOT prove:**

| Non-claim | Why |
|-----------|-----|
| Science is eternally frozen | Lineage may evolve in future product releases |
| All future builds are identical | Rebuilds produce new digests / snapshots |
| Runtime certification is replaced | Runtime cert remains under Runtime authority |
| Installer correctness beyond declared hashes | Certificate binds declared paths/hashes; store policy is separate |

**Evidence requirements (inputs to seal):**

1. Valid snapshot with Artifact Gate PASS  
2. ≥1 platform package + Packaging Gate PASS (release policy may require a platform set)  
3. Consistent `derived_from_snapshot_id` across packages  
4. Checksums consistent with package bytes  
5. Complete `release_manifest.json`  
6. For certified track: Runtime certification `PASS` referenced by snapshot  

---

## 4. Checksum strategy

### Ownership

| Digests | Owner | Location |
|---------|-------|----------|
| **Artifact** digests | BUILD_GRAPH witnesses + snapshot pins | Snapshot + existing FPR/lock/provenance |
| **Package** digests | Checksum emitter after packaging | `dist/release/checksums/` |
| Certificate binding | Certifier | Embeds or references checksum file digest |

### Layout

**Flat (required):**

```text
dist/release/checksums/SHA256SUMS
```

GNU-style lines listing **package files only** (paths relative to repo or to `dist/`):

```text
<sha256>  packages/windows/OraeAevara-1.0.1-windows.msi
<sha256>  packages/linux/OraeAevara-1.0.1-x86_64.AppImage
…
```

**Structured (optional):**

```text
dist/release/checksums/SHA256SUMS.meta.json
```

May include: `snapshot_id`, platform role, primary vs secondary package, algorithm (`sha256`).

### Rules

| Rule | Statement |
|------|-----------|
| Timing | Checksums generated **after** package creation and Packaging Gate |
| Scope | Package plane only; do not re-hash entire science tree into SHA256SUMS as authority |
| Artifact hashes | Remain in snapshot / witnesses; SHA256SUMS may optionally list them only as **non-authoritative convenience** — preferred: keep SHA256SUMS package-only |
| Fail closed | Mismatch between file bytes and SHA256SUMS → Release Gate FAIL |
| Authority | Checksum files are **evidence**, not build authority |

### Relationship graph

```text
snapshot_id
    │
    ├── pins artifact sha256
    │
    └── cited by package_manifest
            │
            └── package_sha256
                    │
                    ├── listed in SHA256SUMS
                    └── bound by release_certificate
```

---

## 5. Evidence lifecycle

```text
BUILD_GRAPH
    │
    ▼
Artifact Gate
    │
    ▼
Release Snapshot          → dist/release/snapshots/<id>/
    │
    ▼
REL-2 Platform Packages   → dist/packages/<platform>/
    │
    ▼
Package Manifests         → dist/release/platforms/<platform>/
    │
    ▼
Checksums                 → dist/release/checksums/
    │
    ▼
Release Manifest          → dist/release/manifests/
    │
    ▼
Release Certificate       → dist/release/certificates/
    │
    ▼
Distribution
```

### Transitions

| From → To | Owner | Inputs | Outputs | Immutable boundary |
|-----------|-------|--------|---------|-------------------|
| BUILD_GRAPH → Artifact Gate | BUILD_GRAPH then Gate | Artifacts + witnesses | Gate PASS/FAIL | Artifacts treated as frozen for this release attempt |
| Artifact Gate → Snapshot | Snapshotter | Gate PASS + artifact digests | `snapshot_manifest.json` | Snapshot sealed; digests pinned |
| Snapshot → Packages | Platform builders | Snapshot only | Files under `dist/packages/` | Package bytes after Packaging Gate |
| Packages → Package Manifests | Same builders | Package path + hash + snapshot ID | `package_manifest.json` | Manifest must not change package hash without re-gate |
| Manifests → Checksums | Checksum emitter | All package files in scope | `SHA256SUMS` (+ optional meta) | Checksum file sealed for this release attempt |
| Checksums → Release Manifest | Aggregator | Snapshot + platform manifests + checksums | `release_manifest.json` | Aggregate description frozen |
| Manifest → Certificate | Certifier | Complete evidence set | `release_certificate.json` | Seal: mutation of any bound path/hash invalidates cert |
| Certificate → Distribution | Publish tooling | Sealed packages + evidence | Public copies | Mirrors must match sealed digests |

---

## 6. Relationship to existing witnesses

REL evidence **references** product witnesses. It does **not** rewrite them.

| Witness | Produced by | Evidence reference |
|---------|-------------|-------------------|
| `release.lock.json` | BUILD_GRAPH (desktop) | Snapshot + Release Manifest `product.release_id` / witness path |
| FPR (`.orae-frontend-provenance.json`) | BUILD_GRAPH | Snapshot `witnesses.frontend_provenance` |
| TER (Tauri embed stamp) | BUILD_GRAPH (desktop) | Snapshot when desktop present |
| Runtime Bundle `manifest.json` | BUILD_GRAPH / Bundle assembly | Snapshot `core_artifacts.runtime_bundle` |
| UAEC `uaec_manifest.json` | BUILD_GRAPH | Snapshot `core_artifacts.uaec` |
| Cosmology provenance | BUILD_GRAPH | Snapshot cosmology witness path + digest |
| Runtime certification | Runtime cert pipeline | Snapshot `runtime_certification` status + path |

### Reference pattern

```text
dist/release/.../*.json  →  { "path": "dist/artifacts/...", "sha256": "<hex>" }
```

Never:

```text
overwrite dist/artifacts/.../release.lock.json
```

Frozen `contract/release/*` and `contract/installer/*` are **historical** and must not be written to as live REL-1D emitters.

---

## 7. Audit and reproducibility model

An auditor with `dist/packages/` + `dist/release/` (+ readable artifact witnesses) must answer:

| Question | Evidence path |
|----------|----------------|
| What exactly was released? | `release_manifest.json` + platform packages + SHA256SUMS |
| What artifact state produced this package? | `derived_from_snapshot_id` → `snapshots/<id>/snapshot_manifest.json` |
| Which Runtime / Calendar / COSMOLOGY lineage? | Snapshot + Release Manifest `architecture` fields |
| Can package hashes be verified? | Recompute sha256 vs SHA256SUMS and package manifests |
| Was Runtime certification present? | Snapshot `runtime_certification.status` + path existence |
| Did all platforms derive from one snapshot? | Compare `derived_from_snapshot_id` across `platforms/*/package_manifest.json` |

### Reproducibility claim (honest)

| Claim | Supported? |
|-------|------------|
| Same snapshot → same package digests if builder is deterministic | Goal; builder determinism is REL-2 quality bar |
| Same source commit → same artifact digests | Depends on BUILD_GRAPH reproducibility (existing product concern) |
| Certificate implies eternal science freeze | **No** |

---

## 8. Failure philosophy

Fail closed (REL-1C continued).

| Condition | Response |
|-----------|----------|
| Missing snapshot | **ERROR:** Cannot package / cannot seal — snapshot required |
| Missing package manifest for declared platform | **ERROR:** Packaging Gate / Release Gate FAIL |
| Checksum mismatch | **ERROR:** Release Gate FAIL |
| Certificate references absent package | **ERROR:** Cannot seal |
| Mixed snapshot IDs across platforms | **ERROR:** Release Gate FAIL |
| Evidence mutation after certificate seal | **ERROR:** Certificate invalid; re-seal required after full re-validation |
| Missing required witness in snapshot | **ERROR:** Artifact Gate / snapshot creation FAIL |

### Forbidden

| Behavior | Status |
|----------|--------|
| Warn and continue | **Forbidden** |
| Silently regenerate missing evidence | **Forbidden** |
| Rebuild artifacts to “repair” evidence | **Forbidden** — requires new BUILD_GRAPH run + new snapshot |
| Backfill certificate without gates | **Forbidden** |

---

## 9. REL-2 readiness check

### What REL-1D provides for wrappers

| Platform wrapper need | Covered by REL-1D? |
|-----------------------|--------------------|
| Where to write packages | Yes — `dist/packages/<platform>/` |
| Where to write package evidence | Yes — `dist/release/platforms/<platform>/package_manifest.json` |
| What snapshot to cite | Yes — `derived_from_snapshot_id` |
| What not to rebuild | Yes — inherited REL-1B/1C |
| Checksum participation | Yes — package digests enter SHA256SUMS after packaging |
| Aggregate release seal | Defined; implemented later (REL-3/4) |

REL-1D is **sufficient** for REL-2 builders to know:

1. Input: sealed snapshot  
2. Output bytes: `dist/packages/<platform>/`  
3. Output evidence: platform package manifest  
4. Fail closed on digest / snapshot mismatch  

### Remaining unanswered design questions (before / beside REL-2)

| Question | Owner phase |
|----------|-------------|
| Signing algorithms, key custody, detached signatures vs embedded | **REL-1E** |
| GitHub Release asset naming, store channels, mirror policy | **REL-1E** |
| Whether snapshot tooling ships before first Windows builder | Recommend **yes** (or lockstep shared module) |
| Exact `snapshot_id` derivation algorithm (hash set vs UUID) | Implementation detail under REL-2/3; contract fields are fixed |
| Minimum platform set for a “complete” product release | Product policy (may be Windows-only first) |
| Determinism requirements for AppImage/EAS outputs | REL-2 quality + REL-1E distribution honesty |

### Recommended sequence

```text
REL-1E — Signing & Distribution Strategy
    │
    ▼
REL-2 — Platform Builders
```

Do not let the first installer script invent evidence paths that contradict this tree.

---

## Files Created

| File |
|------|
| `docs/development/REL_1D_RELEASE_TREE_EVIDENCE_PLANE.md` |

## Files Modified

**None.**

## Provenance Chain Status

| Asset | Status |
|-------|--------|
| Runtime | **UNCHANGED** |
| Bundle | **UNCHANGED** |
| Calendar | **UNCHANGED** |
| COSMOLOGY | **UNCHANGED** |
| Scientific behavior | **UNCHANGED** |
| `build_project.py` / BUILD_GRAPH | **UNCHANGED** |
| Builders | **NOT CREATED** |
| Installers | **NOT CREATED** |
| Signing | **NOT CREATED** |
| CI workflows | **NOT CREATED** |

## REL-2 Readiness

| Criterion | Met? |
|-----------|------|
| Evidence plane philosophy | **Yes** |
| Exact `dist/release/` tree | **Yes** |
| Snapshot / package / release / certificate objects | **Yes** |
| Checksum strategy | **Yes** |
| Witness reference model (non-rewriting) | **Yes** |
| Fail-closed evidence failures | **Yes** |
| Enough for platform wrappers to place outputs | **Yes** |
| Signing / distribution decided | **No — REL-1E** |

## Remaining Work Before Implementation

1. **REL-1E** — Signing & Distribution Strategy (keys, signature placement, GitHub/stores/mirrors).  
2. Then **REL-2** — Platform builders that consume snapshots and emit packages + platform manifests into this tree.  
3. Later **REL-3/4** — Release Manifest aggregation and Release Certificate sealing.

REL-1D is complete when Orae has a permanent constitution for `dist/release/` as proof of what happened — without executable release infrastructure.
