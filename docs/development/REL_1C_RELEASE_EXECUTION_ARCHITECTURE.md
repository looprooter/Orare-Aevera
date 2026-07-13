# REL-1C — Release Execution Architecture Design

| Field | Value |
|-------|-------|
| **Program** | REL-1 — Release Infrastructure 1.0 |
| **Phase** | REL-1C — Release Execution Architecture Design |
| **Status** | Complete (architecture only) |
| **Authority** | Runtime 1.0 Certified (R-5F) · Calendar 1.0 · COSMOLOGY Frozen |
| **Prerequisites** | REL-0A · REL-0B · REL-1A · REL-1B |
| **Date** | 2026-07-12 |
| **Constraint** | Operational constitution only — no builders, installers, signing, CI, or build changes |

---

## 0. Core principle (inherited)

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes certified artifacts.
Platform builders wrap artifacts.
Platform builders never rebuild science.
```

There is **one** production graph. Release Engineering does not create a second one.

REL-1B defined **laws and contracts**.  
REL-1C defines **how the release process runs end-to-end** before any builder code exists.

---

## 1. Release lifecycle

### Canonical sequence

```text
SOURCE
  │
  ▼
BUILD_GRAPH / build_project.py
  │
  ▼
CERTIFIED ARTIFACT LAYER
  │   dist/artifacts/*
  │   dist/runtime_bundle/
  │   witnesses (FPR, TER, release.lock, …)
  │   runtime_certification (when enabled)
  │
  ▼
RELEASE SNAPSHOT                    ← Release Engineering begins here
  │   frozen artifact state + identity
  │
  ▼
PLATFORM PACKAGING (REL-2+)
  │   dist/packages/<platform>/
  │
  ▼
PACKAGE VALIDATION
  │
  ▼
RELEASE MANIFEST + RELEASE CERTIFICATE (REL-3/4)
  │   dist/release/
  │
  ▼
DISTRIBUTION
      GitHub Releases / stores / mirrors
```

### Stage ownership

| Stage | Owner | Allowed inputs | Allowed outputs | Immutable after |
|-------|-------|----------------|-----------------|-----------------|
| **Source** | Science / product repos | — | Code + contracts | Per commit |
| **BUILD_GRAPH** | `build_project.py` | Source + frozen contracts | Artifacts + product witnesses | End of successful build |
| **Certified Artifact Layer** | BUILD_GRAPH + Runtime cert | Artifacts | Cert status / reports | Cert PASS recorded |
| **Release Snapshot** | Release Engineering | Certified artifacts only | Snapshot record + pinned digests | Snapshot creation |
| **Platform Packaging** | Platform builders | **Snapshot only** | Packages under `dist/packages/` | Package write + Packaging Gate |
| **Package Validation** | Release validators | Snapshot + packages | Pass/fail | Gate PASS |
| **Release Certificate** | Release certifier | Validated packages + snapshot | `release_certificate.json` | Certificate seal |
| **Distribution** | Publish tooling | Sealed packages + certificate | Public artifacts | Publication |

### When Release Engineering begins

Release Engineering **starts only after** BUILD_GRAPH has produced a complete artifact set.

It **must not**:

- Call `build_project.py` as a silent packaging side effect  
- Recreate Calendar / Cosmology / Runtime Bundle  
- Treat “latest `dist/artifacts/` on disk” as authoritative without a snapshot  

### Immutability ladder

| Step | What freezes |
|------|----------------|
| Successful `build_project.py` | Artifact bytes on disk (until next rebuild) |
| **Release Snapshot** | Digests + identity of that artifact state for all subsequent packages |
| **Packaging Gate PASS** | Declared package bytes for that platform |
| **Release Certificate** | Attestation that listed packages match the snapshot |
| **Distribution** | Public copies of sealed packages (mirrors must not diverge) |

---

## 2. Release Snapshot concept

### Purpose

The snapshot is the **missing bridge** between:

```text
dist/artifacts/  (+ dist/runtime_bundle/)
        │
        ▼
release snapshot
        │
        ▼
platform builders → dist/packages/
```

It means:

> **Freeze this exact artifact state. Every platform package must derive from it.**

### Problems it prevents

| Failure mode | Without snapshot | With snapshot |
|--------------|------------------|---------------|
| Windows Monday / Linux Tuesday | Different science digests | Same snapshot ID required |
| Accidental rebuild mid-packaging | Silent science drift | Hash mismatch → fail closed |
| Ambiguous “what did we ship?” | Directory contents only | Explicit artifact_manifest |

### Conceptual contents

```text
release_snapshot/
├── snapshot_manifest.json      # schema: orae.release_snapshot/v1
├── references to:
│   ├── product.version
│   ├── product.release_id      # aligned with release.lock when desktop present
│   ├── source_commit           # git SHA of the tree used for BUILD_GRAPH
│   ├── build_timestamp_utc
│   ├── core artifact paths + sha256
│   │     calendar_wasm
│   │     cosmology_bundle
│   │     uaec_manifest
│   │     runtime_bundle
│   │     frontend (FPR entry)
│   │     desktop_shell (optional)
│   ├── witness references
│   │     release.lock / FPR / TER / cosmology provenance / RB witnesses
│   └── runtime_certification reference (PASS required for certified releases)
└── (optional) content-addressed copies or hardlinks — implementation later
```

### Ownership and creation moment

| Question | Answer |
|----------|--------|
| **When created?** | After Artifact Gate PASS on a completed BUILD_GRAPH output |
| **Who creates?** | Future Release Engineering tool (REL-3 orchestrator / dedicated snapshotter) — **not** platform builders |
| **Who consumes?** | All platform builders; Release Certificate; auditors |
| **Who must not create?** | Windows/Linux/macOS/Android/iOS builders (they only *cite* a snapshot) |

### Contract rules

1. Every package declares: `derived_from_snapshot_id = <id>`.  
2. Two packages in one product release **must** share the same snapshot ID.  
3. Rebuilding science requires a **new** snapshot; old packages remain bound to the old one.  
4. Snapshot creation is **read-only** over artifacts: hash, record, pin — do not mutate science files.

### Relationship to REL-1B `release_manifest`

| Object | Role |
|--------|------|
| **Release Snapshot** | Frozen **input** state for packaging |
| **Release Manifest** | Aggregated **output** description (artifacts + packages + integrity) |
| **Release Certificate** | Attestation over a completed release |

Lifecycle: Snapshot → Packages → Manifest → Certificate.

---

## 3. Versioning authority

### Existing vocabularies (audit)

| Vocabulary | Current locus | Nature |
|------------|---------------|--------|
| Product release version | `engine/engine_version.py` → `PRODUCT_RELEASE_VERSION` | User-facing product |
| Engine contract | `ENGINE_CONTRACT_VERSION` | API/contract surface |
| WASM engine version | `WASM_ENGINE_VERSION` | Calendar engine implementation |
| Calendar artifact ID | `CERTIFIED_ARTIFACT_ID` (e.g. `calendar_v1-1-1`) | Calendar pack identity |
| Runtime Architecture | Runtime 1.0 docs / certificate | Frozen architecture lineage |
| `release.lock` / `release_id` | `dist/artifacts/desktop/release.lock.json` | Digest-bound **artifact instance** |
| Frozen `contract/release/*` | Historical JSON | Remnant — not live version authority |

### Ownership boundaries (law)

| Identity | Owner | Changes when |
|----------|-------|--------------|
| **Product version** (`Orae Aevara v1.0.1`) | Product release process (declared in `PRODUCT_RELEASE_VERSION` / future release tooling) | Ship decision (features, packaging, fixes) |
| **Runtime Architecture** (`1.0`) | Runtime governance | Only Runtime 2.0 (or equivalent) |
| **Calendar Architecture** (`1.0` / artifact lineage) | Calendar freeze governance | Calendar architecture bump |
| **COSMOLOGY lineage** | COSMOLOGY freeze governance | Explicit science lineage change |
| **Artifact instance / `release_id`** | BUILD_GRAPH witnesses (`release.lock`) | Any rebuild that changes bound digests |
| **Snapshot ID** | Release snapshotter | New freeze of an artifact instance |
| **Package version string** | Usually equals product version | Same as product ship |

### Critical principle

```text
Product releases are not architecture versions.
```

Examples:

| Event | Product | Runtime Arch | Calendar Arch | COSMOLOGY |
|-------|---------|--------------|---------------|-----------|
| UI packaging fix | 1.0.1 → 1.0.2 | 1.0 | 1.0 | unchanged |
| Runtime 2.0 | may bump major product | **2.0** | may stay 1.0 | may stay frozen |
| Science recalibration | product bump as decided | unchanged unless Runtime changes | may bump | **changes** |

### Who owns “1.0.0”?

- **User-facing “Orae Aevara 1.0.0”** → **Product version authority**  
- **“Runtime 1.0”** → **Runtime architecture authority**  
- They must **never** be conflated in manifests or certificates  

Release documents must list both where relevant:

```text
product.version = 1.0.1
architecture.runtime = 1.0
architecture.calendar = 1.0
cosmology.lineage = <frozen identifier>
artifact.release_id = <digest>
snapshot.id = <snapshot digest or UUID bound to digests>
```

---

## 4. Validation gate architecture

Three conceptual gates. **Not implemented in this phase.**

### Artifact Gate

**When:** Before snapshot creation (and again as preflight for packaging if snapshot is old).

**Verifies:**

| Check | Fail if |
|-------|---------|
| Required artifacts exist | Missing `engine.wasm`, cosmology bundle, UAEC, Runtime Bundle, frontend as required |
| Digests match witnesses | File hash ≠ FPR / provenance / RB / `release.lock` |
| Witnesses exist | Missing FPR, cosmology provenance, RB manifest, etc. |
| Runtime certification | Required PASS for “certified release”; SKIP only if explicitly non-certified track |

**Owner:** Release snapshotter / Artifact Gate tool.  
**On fail:** No snapshot. No packaging.

### Packaging Gate

**When:** After each platform builder runs.

**Verifies:**

| Check | Fail if |
|-------|---------|
| Package file exists at declared path | Missing output |
| Package declared `derived_from_snapshot_id` | Missing or wrong snapshot |
| Input digests still match snapshot | Science or shell inputs mutated |
| No science mutation | Builder wrote under `dist/artifacts/` or regenerated RB |
| Platform metadata valid | Broken installer/AppImage/APK structure (platform-specific rules) |

**Owner:** Per-builder validator or shared Packaging Gate.  
**On fail:** Package rejected; must not enter Release Gate set.

### Release Gate

**When:** After intended platform set is packaged (one or many platforms).

**Verifies:**

| Check | Fail if |
|-------|---------|
| All packages share one snapshot ID | Mixed snapshots |
| Release manifest complete | Missing required fields / platforms declared inconsistently |
| Checksums consistent | Manifest hash ≠ package file |
| Certificate can be generated | Incomplete evidence plane |

**Owner:** Release orchestrator (REL-3/4).  
**On fail:** No Release Certificate; no distribution.

### Gate order

```text
Artifact Gate → Snapshot → (for each platform: Package → Packaging Gate) → Release Gate → Certificate → Distribute
```

---

## 5. Platform execution model

Every platform follows the same operational pattern:

```text
Release Snapshot
      │
      ▼
Platform wrap only
      │
      ▼
dist/packages/<platform>/
```

No platform has special authority over science.

### Windows

```text
Snapshot
  → consume dist/artifacts/desktop/ (exe + staged tree + release.lock)
  → optional packaging/windows/OraeAevara.ico
  → produce dist/packages/windows/*
```

### Linux

```text
Snapshot
  → consume frontend + Runtime Bundle (and/or Linux desktop binary when present)
  → produce AppImage / Flatpak / etc. under dist/packages/linux/
```

### macOS

```text
Snapshot
  → consume macOS desktop artifacts when produced by BUILD_GRAPH on macOS hosts
  → produce .app / .dmg under dist/packages/macos/
```

### Android

```text
Snapshot
  → consume staged Expo assets + Runtime Bundle mirrors from BUILD_GRAPH
  → EAS/Gradle as packaging only
  → produce APK/AAB under dist/packages/android/
```

### iOS

```text
Snapshot
  → consume staged Expo assets + Runtime Bundle mirrors
  → EAS/Xcode as packaging only
  → produce IPA under dist/packages/ios/
```

### Universal prohibitions (all platforms)

| Forbidden | Reason |
|-----------|--------|
| Run Event Resolver | Science |
| Rebuild WASM | Science |
| Rebuild Cosmology / Pyodide bundle | Science |
| Regenerate Runtime Bundle | Artifact authority |
| Modify `contract/freeze` / temporal contracts | Frozen law |
| Silently invoke `build_project.py` | Hidden second graph |

---

## 6. CI/CD future architecture (design only)

### Responsibility split

```text
CI (artifact plane)
  Build artifacts via BUILD_GRAPH
        │
        ▼
  Certify (Runtime certification)
        │
        ▼
  Artifact Gate
        │
        ▼
  Create Release Snapshot
        │
        ▼
  [hand off snapshot identity]


Release environment (packaging plane)
  Consume Snapshot ONLY
        │
        ├── Windows builder
        ├── Linux builder
        ├── macOS builder
        ├── Android builder
        └── iOS builder
        │
        ▼
  Packaging Gate (per package)
        │
        ▼
  Release Gate + Certificate


Distribution plane
  Consume sealed packages + certificate
        │
        ├── GitHub Release
        ├── Stores
        └── Mirrors
```

### Critical rule

```text
Packaging automation must consume a Release Snapshot.
It must not silently call build_project.py.
```

If artifacts are missing, **fail** and require an explicit artifact rebuild job — never an implicit rebuild inside a packaging job.

### CI must never

- Rebuild science “to help packaging”  
- Mix packages from different jobs without a shared snapshot ID  
- Publish without Release Gate PASS  

Workflows are **not created** in REL-1C.

---

## 7. Failure philosophy

Release Engineering **fails closed**, matching Runtime’s discipline.

### Required behaviors

| Condition | Correct response |
|-----------|------------------|
| Missing Cosmology bundle | **ERROR:** Release snapshot incomplete. Required artifact missing: `dist/artifacts/pyodide/cosmology_bundle.zip` |
| Hash mismatch vs witness | **ERROR:** Artifact Gate failed. Digest mismatch for `<path>` |
| Missing FPR / `release.lock` when required | **ERROR:** Required witness missing |
| Runtime certification FAIL | **ERROR:** Cannot create certified release snapshot |
| Packaging mutated `dist/artifacts/` | **ERROR:** Packaging Gate failed — science mutation detected |
| Packages cite different snapshots | **ERROR:** Release Gate failed — snapshot inconsistency |
| “Continue anyway” | **Forbidden** |

### Invalid (must never be policy)

```text
Missing cosmology bundle — continue packaging.
Witness mismatch — warn and ship.
Certification skipped — still call it certified.
```

### Valid degraded tracks (explicit only)

A **non-certified** engineering track may exist later for internal testing, but it:

- Must be labeled non-certified in snapshot and manifest  
- Must never produce a Release Certificate claiming certified status  
- Must never be the default distribution path  

---

## 8. REL-2 readiness requirements

### Must exist before REL-2 code (documentation — already this program)

| Requirement | Status |
|-------------|--------|
| REL-1B contracts (manifest, builder MAY/MUST NOT, directories) | ✅ |
| REL-1C lifecycle | ✅ (this document) |
| Release Snapshot contract | ✅ (conceptual) |
| Version ownership model | ✅ |
| Validation gates philosophy | ✅ |
| Platform execution model | ✅ |
| Fail-closed philosophy | ✅ |

### Must still be designed before / alongside early REL-2 (later REL-1)

| Item | Phase |
|------|-------|
| Exact `dist/release/` evidence layout | **REL-1D** |
| Signing & distribution strategy | **REL-1E** |

### Must not exist yet (correct)

| Item | Status |
|------|--------|
| `build_*_release.py` | **Not created** |
| Installers | **Not created** |
| Signing automation | **Not created** |
| GitHub publish workflows | **Not created** |
| Snapshot implementation | **Not created** |

### REL-2 implementation mandate

REL-2 may only implement what REL-1 has defined:

1. Consume a **Release Snapshot** (or, until snapshot tooling exists, an explicitly documented interim that still fail-closes on hash mismatch — preferred: implement snapshot first or in lockstep).  
2. Write only under `dist/packages/<platform>/`.  
3. Never rebuild science.  
4. Emit package identity sufficient for Packaging Gate.

**Recommendation:** Prefer **REL-1D → REL-1E → REL-2**, or implement snapshot contract stubs as the first REL-2 shared module before platform-specific installers.

---

## Deliverable integrity

### Files created

| File |
|------|
| `docs/development/REL_1C_RELEASE_EXECUTION_ARCHITECTURE.md` |

### Files modified

**None.**

### Confirmation

| Asset | Status |
|-------|--------|
| Runtime | **UNCHANGED** |
| Bundle | **UNCHANGED** |
| Calendar | **UNCHANGED** |
| COSMOLOGY | **UNCHANGED** |
| Scientific behavior | **UNCHANGED** |
| Installer V2 | **NOT CREATED** |
| Release builders | **NOT CREATED** |
| BUILD_GRAPH / `build_project.py` | **UNCHANGED** |

---

## Success criteria checklist

| Criterion | Met? |
|-----------|------|
| Release lifecycle defined | **Yes** |
| Release Snapshot architecture defined | **Yes** |
| Version ownership model defined | **Yes** |
| Validation gate model defined | **Yes** |
| Platform execution model defined | **Yes** |
| CI/CD architecture defined (no workflows) | **Yes** |
| Failure philosophy defined | **Yes** |
| REL-2 prerequisites stated | **Yes** |
| No executable release infrastructure added | **Yes** |

---

## Next phases (recommended)

1. **REL-1D** — Release Tree & Evidence Plane (`dist/release/` exact contents)  
2. **REL-1E** — Signing & Distribution Strategy  
3. **REL-2** — Platform Builders (implementation under these laws)

Do not let REL-2 force unanswered operational decisions.
