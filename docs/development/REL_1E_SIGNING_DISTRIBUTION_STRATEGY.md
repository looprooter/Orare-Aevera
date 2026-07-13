# REL-1E — Signing & Distribution Strategy Design

| Field | Value |
|-------|-------|
| **Program** | REL-1 — Release Infrastructure 1.0 |
| **Phase** | REL-1E — Signing & Distribution Strategy Design |
| **Status** | Complete (architecture only) |
| **Authority** | Runtime 1.0 Certified (R-5F) · Calendar 1.0 · COSMOLOGY Frozen |
| **Prerequisites** | REL-0A · REL-0B · REL-1A · REL-1B · REL-1C · REL-1D |
| **Date** | 2026-07-12 |
| **Constraint** | Trust & distribution constitution only — no keys, signing code, CI, publishing, or builders |

---

## 0. Inherited law

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes certified artifacts.
Platform builders wrap artifacts.
Platform builders never rebuild science.
```

| Phase | Boundary defined |
|-------|------------------|
| REL-1A | Artifact authority (what exists) |
| REL-1B | Release contracts |
| REL-1C | Execution lifecycle + snapshots |
| REL-1D | Evidence plane (`dist/release/`) |
| **REL-1E** | **Trust + distribution** |

Historical `contract/release/*` and `contract/installer/*` remain non-authority.

---

## 1. Signing philosophy

### Why Orae signs packages

Users and auditors need cryptographic proof that a downloaded binary/installer came from **Orae’s release signing authority**, not from a modified mirror or a spoofed upload.

### What signing proves

| Proves | Does not prove |
|--------|----------------|
| Authenticity of the **package plane** object | Scientific correctness |
| Integrity of signed bytes since signing | Runtime architecture validity |
| Attribution to a declared signing key | Calendar / Cosmology correctness |
| Continuity when timestamped (where supported) | Artifact reproducibility forever |

### Core statement

```text
Signatures authenticate delivery artifacts.
They do not become a second artifact authority.
```

### Permanent rejections

| Rejected pattern | Reason |
|------------------|--------|
| Signature replaces Runtime certification | Wrong trust layer |
| Signature proves science | Science lives in BUILD_GRAPH + contracts |
| Signature replaces Release Certificate / evidence | Evidence proves snapshot↔package relationship |
| Signing under `dist/release/` as if it produced artifacts | Evidence is not a producer |

---

## 2. Three trust layers (constitution)

```text
Runtime Certification
        |
        | "Was this Orae Runtime / science instance valid?"
        ↓

Release Certificate
        |
        | "Did these packages come from this certified snapshot?"
        ↓

Platform Signature
        |
        | "Did this package come from Orae's signing authority?"
        ↓

Distribution Platform
        |
        | transports sealed artifacts (no authority to alter)
        ↓

User Device / Store Verification
```

| Layer | Authority | Plane | Primary artifact |
|-------|-----------|-------|------------------|
| **Runtime Certification** | Runtime governance | Artifact / cert | `dist/runtime_certification/` |
| **Release Certificate** | Release Engineering | Evidence | `dist/release/certificates/release_certificate.json` |
| **Platform Signature** | Orae signing authority (+ OS vendor where required) | Package | Signed files under `dist/packages/` |
| **Distribution** | Transport only | External | GitHub / stores / mirrors |

### Non-substitution law

| Layer | Does **not** replace |
|-------|----------------------|
| Platform Signature | Runtime certification, Release Certificate, science |
| Release Certificate | Platform signatures, Runtime certification |
| Runtime Certification | Package signing, Release Certificate |

---

## 3. Signing boundary model

```text
BUILD_GRAPH
    │
    ▼
Certified Artifact Layer
    │
    ▼
Release Snapshot
    │
    ▼
Platform Builder
    │
    ▼
Package  (dist/packages/)
    │
    ▼
Signature  (package-plane + optional evidence-plane)
    │
    ▼
Release Evidence  (dist/release/)
    │
    ▼
Distribution  (copy sealed only)
```

### Plane answer (critical)

| Question | Answer |
|----------|--------|
| Is signing part of the **package** plane or **evidence** plane? | **Both, with different objects** |
| **Package signatures** | Authenticate user-facing binaries/packages (**primary**) |
| **Evidence signatures** | Authenticate release manifests/certificates (**secondary**, seals the proof graph) |
| Artifact-plane science files | **Not** primary distribution signing targets |

### Platform builders MAY

- Package from a Release Snapshot  
- Sign package outputs  
- Attach or emit detached signatures  
- Emit platform package manifests (REL-1D)  
- Record signature paths / digests in evidence  

### Platform builders MUST NOT

- Rebuild artifacts / science  
- Regenerate Runtime Bundle  
- Modify witnesses (FPR, TER, `release.lock`, Cosmology provenance, …)  
- Treat OS store signing as a substitute for Orae Release Certificate  

---

## 4. What gets signed

### Artifact plane (BUILD_GRAPH authority)

Examples: `engine.wasm`, Cosmology bundle, Runtime Bundle trees.

| Policy | Decision |
|--------|----------|
| Primary user distribution signing? | **No** |
| Protected by | Existing digests + witnesses + snapshot pins |
| Future optional | Internal notarization of artifact trees is out of REL-1E scope unless a later need is proven |

Users verify science **via snapshot + witnesses + Release Certificate**, not by Authenticode on `engine.wasm`.

### Package plane (primary signing targets)

| Target | Plane | Signer |
|--------|-------|--------|
| Windows installer / MSI / setup | Package | REL-2 Windows builder + Authenticode |
| Portable Windows archive / exe | Package | Same (if shipped) |
| Linux AppImage | Package | REL-2 Linux builder |
| Flatpak / repo packages | Package | Builder + distro/repo signing as applicable |
| macOS `.app` / `.dmg` / `.pkg` | Package | REL-2 macOS + Apple Developer ID |
| Android APK / AAB | Package | REL-2 Android + Android signing keys |
| iOS IPA / App Store package | Package | REL-2 iOS + Apple identity |

### Evidence plane (secondary signing targets)

| Object | Signing treatment |
|--------|-------------------|
| `package_manifest.json` | Detached signature **or** covered by parent release evidence seal |
| `release_manifest.json` | Detached signature required for sealed official releases |
| `release_certificate.json` | Detached signature required for sealed official releases |
| `SHA256SUMS` | Detached signature required when packages are official |
| Snapshot manifest | Detached signature recommended at snapshot seal (before packaging) |

**Embedded vs detached for evidence:** prefer **detached** (`.sig` or platform-equivalent) so JSON remains readable and tools do not rewrite sealed content.

---

## 5. Signature placement strategy

### Adopted layout

```text
dist/
├── packages/
│   ├── windows/
│   │   ├── OraeAevara-<ver>-windows.<ext>      # signed in-place when platform embeds (Authenticode)
│   │   └── OraeAevara-<ver>-windows.<ext>.sig  # detached when platform uses detached model
│   ├── linux/
│   │   ├── *.AppImage
│   │   └── *.AppImage.sig                      # or AppImage-embedded signature per chosen tool
│   ├── macos/   …
│   ├── android/ …
│   └── ios/     …
│
└── release/
    ├── snapshots/<id>/snapshot_manifest.json
    ├── snapshots/<id>/snapshot_manifest.json.sig
    ├── platforms/<p>/package_manifest.json
    ├── platforms/<p>/package_manifest.json.sig   # optional if covered by release seal
    ├── checksums/SHA256SUMS
    ├── checksums/SHA256SUMS.sig
    ├── manifests/release_manifest.json
    ├── manifests/release_manifest.json.sig
    ├── certificates/release_certificate.json
    ├── certificates/release_certificate.json.sig
    └── signatures/                               # optional index (non-authoritative catalog)
        └── signature_index.json                  # fingerprints, paths, algorithms
```

### Placement rules

| Kind | Where | Why |
|------|-------|-----|
| **Embedded platform signatures** | Inside package (Authenticode, Apple code sign, APK v2/v3, etc.) | Required by OS / store trust |
| **Detached package signatures** | Sibling `.sig` next to package **and/or** indexed under `release/signatures/` | Portable verify; useful for AppImage/GPG |
| **Evidence signatures** | Sibling `.sig` next to evidence JSON + checksums | Keeps evidence plane readable; seals proof graph |
| **Signature index** | `dist/release/signatures/signature_index.json` | Discovery aid; **not** a substitute for real signatures |

### Rule

Distribution publishes **both** the package and its verification materials (embedded trust + detached evidence). Mirrors must copy the full sealed set.

---

## 6. Key ownership model

**No keys are created in this phase. No secrets are stored in the repository.**

### Key classes

```text
Development Signing Keys
        |
        | internal / CI test / unsigned-labeled tracks only

Release Signing Keys
        |
        | official user distribution only

Emergency Recovery Keys
        |
        | compromise response / re-establishment of trust
```

| Class | Purpose | Production use? |
|-------|---------|-----------------|
| Development | Local/CI packaging experiments | **Never** labeled as official certified release |
| Release | Public GitHub / stores / mirrors | **Yes** — only this class for “official” |
| Emergency Recovery | Rotate after compromise; re-sign policy documents | Controlled offline ceremony |

### Ownership philosophy

| Principle | Statement |
|-----------|-----------|
| Authority | Orae project signing authority owns Release keys |
| Separation | Dev keys ≠ Release keys (materially and organizationally) |
| Access | Least privilege; dual control preferred for Release key use |
| Storage | Release private keys offline or HSM / equivalent; never in git |
| Fingerprints | Public fingerprints recorded in evidence / docs (non-secret) |
| Vendors | Apple / Google / Microsoft trust chains are **additional** platform authorities, not Orae science authorities |

---

## 7. Key rotation strategy

### Normal rotation

1. Generate new Release key (ceremony).  
2. Publish new fingerprint in signed policy / signature index.  
3. New packages signed with new key.  
4. Old releases remain signed with old key; verification uses **historical fingerprint** bound in that release’s certificate / index.  

### Compromise response

1. Revoke / cease use of compromised key (platform CA revocation where applicable).  
2. Announce compromise + new fingerprints.  
3. Re-issue **new** packages from the **same** Release Snapshot where possible (re-sign packages; do not rebuild science).  
4. Seal a new Release Certificate noting re-sign event (same `snapshot_id`, new package digests if re-packaging forced, else same digests with new signatures).  

### Historical verification

```text
Old Package
    ├── old signature
    ├── old signing key fingerprint
    └── historical release_certificate (+ .sig)
```

Rotation **must not** invalidate the ability to verify past sealed releases.

### Continuity fields (conceptual)

Release Certificate / signature index should record:

- `signing_key_fingerprint`  
- `signing_key_valid_from` / `valid_to` (policy)  
- `superseded_by` (optional)  
- `revocation_status`  

---

## 8. Platform signing strategy (design only)

### Windows

| Topic | Strategy |
|-------|----------|
| Mechanism | **Authenticode** for official Windows packages |
| Targets | Sign **both** primary installer (e.g. MSI/setup) **and** shipped EXE when distributed as portable/direct |
| Timestamp | Use a trusted **timestamp server** so signatures remain verifiable after cert expiry |
| EV certificate | **Preferred** for SmartScreen reputation on public releases; not a science requirement. Product decision may phase: standard code-signing → EV as distribution matures |
| Portable | Supported if shipped; must be Authenticode-signed for “official” label |
| Orae vs Microsoft | Authenticode proves publisher identity to Windows; Orae Release Certificate still required for snapshot binding |

### macOS

| Topic | Strategy |
|-------|----------|
| App | **Developer ID Application** for `.app` |
| Installer | **Developer ID Installer** when shipping `.pkg` |
| Notarization | Required for Gatekeeper-friendly distribution outside App Store |
| Stapling | Staple notarization ticket to distributed disk image / app where applicable |
| Authority split | Apple trust = OS gate; Orae Release Certificate = snapshot↔package proof |

### Linux

| Topic | Strategy |
|-------|----------|
| AppImage | Detached **GPG/minisign** (or AppImage-native signature) for official AppImages |
| Flatpak | Follow Flatpak remote signing / GPG; Orae still emits package manifest + Release Certificate |
| Distro repos | Distro may add repo signing; that is **additional**, not replacement |
| Primary Orae proof | Detached sig + SHA256SUMS.sig + Release Certificate |

### Android

| Topic | Strategy |
|-------|----------|
| APK | App signing key (v2/v3) owned by Orae Release authority for sideload/direct |
| AAB + Play | Prefer **Play App Signing**: upload key Orae-controlled; Google may re-sign distribution APKs |
| Boundary | Play infrastructure does **not** replace Orae Release Certificate / snapshot evidence |
| Recovery | Documented upload-key reset via Play Console + Emergency Recovery key class for Orae evidence re-seal |

### iOS

| Topic | Strategy |
|-------|----------|
| Identity | Apple Developer signing identity |
| Profiles | Provisioning as required for TestFlight / App Store |
| Distribution | App Store / TestFlight is Apple’s transport + gate |
| Boundary | Apple distribution authority ≠ Orae artifact / science authority; Release Certificate still binds to snapshot |

---

## 9. Distribution strategy

```text
dist/packages/
        │
        ▼
    Sign (platform + detached as required)
        │
        ▼
dist/release/  (manifests, checksums, certificate, .sig files)
        │
        ▼
    Publish sealed set
        │
        ├── GitHub Releases
        ├── App stores
        └── Mirrors / direct download
```

### Permanent distribution law

```text
Distribution systems transport sealed releases.
They do not rebuild, modify, replace, or regenerate evidence.
```

| Channel | Role |
|---------|------|
| GitHub Releases | Host sealed packages + evidence archive (recommended: attach `dist/release/` tarball or equivalent) |
| App stores | Platform-gated transport; may re-wrap (Play) under platform rules — Orae evidence still published alongside or via GitHub |
| Mirrors | Byte-identical copies; divergence = failure |

### Sealed set (minimum for official release)

1. Signed package(s) under `dist/packages/`  
2. Platform package manifest(s)  
3. `SHA256SUMS` + `.sig`  
4. `release_manifest.json` + `.sig`  
5. `release_certificate.json` + `.sig`  
6. Snapshot reference (include snapshot manifest in evidence publish)  

---

## 10. Verification workflow

```text
Download Package (+ evidence)
        │
        ▼
Verify Platform Signature          ← OS / GPG / APK / Apple
        │
        ▼
Verify Package Manifest            ← hash + snapshot_id
        │
        ▼
Verify SHA256SUMS (+ .sig)
        │
        ▼
Verify Release Certificate (+ .sig)
        │
        ▼
Confirm Snapshot Identity
        │
        ▼
Confirm Artifact Lineage           ← witnesses referenced, not rewritten
```

### Fail-closed cases

| Failure | Response |
|---------|----------|
| Invalid platform signature | **Reject** — not authentic |
| Unknown / untrusted signing key | **Reject** (unless explicitly verifying historical fingerprint from sealed cert) |
| Certificate ↔ package hash mismatch | **Reject** |
| Package hash ≠ SHA256SUMS | **Reject** |
| Snapshot ID mismatch across packages | **Reject** |
| Missing Release Certificate on “official” claim | **Reject** |
| Runtime certification FAIL on certified track | **Reject** upstream (never reach official seal) |

Warnings without abort are **forbidden** for official verification.

---

## 11. Relationship to REL-1D evidence plane

```text
release_certificate.json (+ .sig)
        │
        ├── release_manifest.json (+ .sig)
        │
        ├── snapshot_manifest.json (+ .sig)
        │
        ├── platforms/*/package_manifest.json
        │
        ├── checksums/SHA256SUMS (+ .sig)
        │
        └── signatures/signature_index.json (optional catalog)
```

### Untouched witnesses (reference only)

| Witness | REL-1E action |
|---------|---------------|
| `release.lock.json` | Reference via snapshot / manifest |
| FPR / TER | Reference |
| Runtime certification | Reference status |
| UAEC / Runtime Bundle manifests | Reference |
| Cosmology provenance | Reference |

REL-1E **does not rewrite** them.

### Certificate vs signature fields (conceptual)

Release Certificate should include or point to:

- `snapshot_id`  
- Package paths + sha256  
- Platform signature presence indicators / digests of signature files where applicable  
- Release signing key fingerprints used  
- Runtime certification reference  

It does **not** embed private keys or become Authenticode.

---

## 12. Distribution failure philosophy

### Reject

| Situation | Status |
|-----------|--------|
| Unsigned package marked official / certified release | **Forbidden** |
| Invalid signature with “warn and continue” | **Forbidden** |
| Release Certificate without matching package authenticity | **Forbidden** |
| Modified package after signing | **Forbidden** — re-sign + re-seal |
| Mirror bytes ≠ sealed digests | **Forbidden** — fail closed |
| Calling unsigned builds “certified releases” | **Forbidden** |

### Allowed (explicitly labeled)

| Track | Label required |
|-------|----------------|
| Development builds | `development` / `unsigned` / `dev-key` |
| Internal CI artifacts | Not published as official |
| Engineering non-certified track | Per REL-1C: never claim certified |

---

## 13. REL-2 readiness

### What REL-1E provides to builders

| Expectation | Defined |
|-------------|---------|
| Signing interface (when / what / where) | **Yes** |
| Package trust model | **Yes** |
| Evidence signature relationship | **Yes** |
| Distribution copy-only rule | **Yes** |
| Verification chain | **Yes** |
| Key ownership philosophy | **Yes** (no keys created) |

### REL-2 builders must

1. Package per **REL-1B**  
2. Consume snapshot per **REL-1C**  
3. Emit evidence per **REL-1D**  
4. Sign packages (and participate in evidence sealing) per **REL-1E**  
5. Never rebuild science  

### REL-2 may defer

- Actual key ceremonies (ops)  
- EV purchase  
- Apple/Google enrollment  

…but must not invent conflicting paths or claim unsigned builds are official.

### Recommended post-REL-1 sequence

```text
REL-2 — Platform Builders
    ↓
REL-3 — Release Aggregation Tooling
    ↓
REL-4 — Certificate + Distribution Automation
```

Signing **implementation** and publish automation land with REL-2/4 under this constitution; keys remain outside the repo.

---

## Files Created

| File |
|------|
| `docs/development/REL_1E_SIGNING_DISTRIBUTION_STRATEGY.md` |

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
| BUILD_GRAPH / `build_project.py` | **UNCHANGED** |
| Existing witnesses | **UNCHANGED** |
| Keys / certificates / signing code | **NOT CREATED** |
| Builders / installers / CI / publishing | **NOT CREATED** |

## Deviations from REL-1 architecture

**None.** REL-1E extends REL-1D with `dist/release/signatures/` as an optional index and sibling `.sig` files; package bytes remain under `dist/packages/`.

## Remaining Work Before REL-2

| Item | Notes |
|------|-------|
| Operational key ceremony | Outside repo; follow key classes above |
| Platform account enrollment | Apple / Google / Authenticode cert procurement |
| Snapshot tooling stub | Strongly recommended before or lockstep with first builder |
| Product policy | Minimum platform set for first official release; EV timing |

## Success Criteria Checklist

| Criterion | Met? |
|-----------|------|
| Signing authority defined | **Yes** |
| Package signing boundaries defined | **Yes** |
| Evidence signing relationship defined | **Yes** |
| Platform trust layers separated | **Yes** |
| Distribution philosophy defined | **Yes** |
| Verification chain defined | **Yes** |
| No signing implementation | **Yes** |
| No keys / builders / CI | **Yes** |

---

## End state — Release constitution complete

| Phase | Role |
|-------|------|
| REL-1A | What exists |
| REL-1B | Contract law |
| REL-1C | Execution lifecycle |
| REL-1D | Evidence plane |
| **REL-1E** | **Trust & distribution model** |

Only after this foundation may **REL-2** create executable platform wrappers.
