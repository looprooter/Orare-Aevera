# REL-1B — Release Contract Design

| Field | Value |
|-------|-------|
| **Program** | REL-1 — Release Infrastructure 1.0 |
| **Phase** | REL-1B — Release Contract Design |
| **Status** | Complete (architecture only) |
| **Authority** | Runtime 1.0 Certified (R-5F) · Calendar 1.0 · COSMOLOGY Frozen |
| **Prerequisites** | REL-0A · REL-0B · REL-1A |
| **Date** | 2026-07-12 |
| **Constraint** | Contracts and laws only — no builders, installers, signing, or publishing |

---

## 0. Release philosophy

Release Engineering exists to answer:

> **How do certified Orae artifacts become user-facing packages without becoming a second science engine?**

| Layer | Owns | Must never own |
|-------|------|----------------|
| **BUILD_GRAPH / `build_project.py`** | Calendar WASM, Cosmology bundle, UAEC, Runtime Bundle, frontend, desktop shell, product witnesses | Installers, store packages, GitHub publish |
| **Release Engineering** | Manifests, package trees, release certificates, platform wrappers | Scientific recalculation, Bundle regeneration, temporal contracts |
| **Distribution** | Delivery of packages (stores, GitHub Releases, mirrors) | Artifact production |

### Central law

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes those artifacts.
Platform builders wrap artifacts.
Platform builders never rebuild science.
```

### Permanent rejections

| Rejected pattern | Reason |
|------------------|--------|
| `INSTALLER_BUILD_GRAPH.md` | Competing production authority |
| `RELEASE_BUILD_GRAPH.md` | Competing production authority |
| `installer/{runtime,calendar,cosmology}/` source trees | Duplicate science under packaging |
| Platform script that runs Calendar/COSMOLOGY | Science ownership leak |
| Resurrecting Installer Pipeline V1 | Retired under `_archive/installer_pipeline_v1/` |

There is **one** production graph: `docs/development/BUILD_GRAPH.md` (extended by documentation, never replaced).

---

## 1. Release Manifest Contract

### Purpose

`release_manifest.json` **describes** a release instance.

It does **not** build, sign, or publish anything.

It answers:

> This package set contains these artifacts, produced by these authorities, with these identities and witnesses.

### Ownership

| Role | Owner |
|------|-------|
| Schema / contract law | Release Engineering 1.0 (this document) |
| Emission (future) | REL-3/REL-4 release orchestrator — **not** `build_project.py` |
| Consumption | Platform validators, Release Certificate, distribution tooling |

`build_project.py` continues to produce **artifacts and product witnesses**. It does not write `release_manifest.json` in REL-2 (builders may write **platform** package manifests; the **release** manifest aggregates them later).

### Conceptual schema

```json
{
  "schema": "orae.release_manifest/v1",
  "product": {
    "name": "Orae Aevara",
    "version": "1.0.1",
    "release_id": "<digest binding core artifact identities>",
    "engine_contract_version": "v1"
  },
  "architecture": {
    "runtime": "1.0",
    "calendar": "1.0",
    "cosmology": "frozen lineage as certified"
  },
  "produced_by": {
    "artifact_build_command": "poetry run python scripts/build/build_project.py",
    "build_graph": "docs/development/BUILD_GRAPH.md",
    "artifact_completed_at_utc": "<ISO-8601>"
  },
  "core_artifacts": {
    "calendar_wasm": {
      "path": "dist/artifacts/wasm/engine.wasm",
      "sha256": "<hex>"
    },
    "calendar_artifact_pack": {
      "path": "wasm/calendar/artifact_pack.json",
      "sha256": "<hex>"
    },
    "cosmology_bundle": {
      "path": "dist/artifacts/pyodide/cosmology_bundle.zip",
      "sha256": "<hex>"
    },
    "uaec": {
      "path": "dist/artifacts/unified/",
      "manifest_path": "dist/artifacts/unified/uaec_manifest.json",
      "manifest_sha256": "<hex>"
    },
    "runtime_bundle": {
      "path": "dist/runtime_bundle/",
      "manifest_path": "dist/runtime_bundle/manifest.json",
      "bundle_manifest_sha256": "<hex>"
    },
    "frontend": {
      "path": "dist/artifacts/frontend/",
      "fpr_path": "dist/artifacts/frontend/.orae-frontend-provenance.json",
      "entry_bundle_sha256": "<hex>"
    },
    "desktop_shell": {
      "path": "dist/artifacts/desktop/tauri/OraeAevara.exe",
      "sha256": "<hex>",
      "optional": true
    }
  },
  "witnesses": {
    "release_lock": {
      "path": "dist/artifacts/desktop/release.lock.json",
      "release_id": "<must match product.release_id when desktop present>"
    },
    "frontend_provenance": {
      "path": "dist/artifacts/frontend/.orae-frontend-provenance.json"
    },
    "tauri_embed": {
      "path": "tauri/src-tauri/target/release/.orae-tauri-embed-stamp.json",
      "optional_until_desktop": true
    },
    "cosmology_bundle_provenance": {
      "path": "dist/artifacts/pyodide/.orae-cosmology-bundle-provenance.json"
    },
    "runtime_certification": {
      "path": "dist/runtime_certification/runtime_certification.json",
      "status": "PASS|SKIP|FAIL"
    }
  },
  "platforms": {
    "windows": { "status": "absent|packaged", "package_path": null, "package_sha256": null },
    "linux":   { "status": "absent|packaged", "package_path": null, "package_sha256": null },
    "macos":   { "status": "absent|packaged", "package_path": null, "package_sha256": null },
    "android": { "status": "absent|packaged", "package_path": null, "package_sha256": null },
    "ios":     { "status": "absent|packaged", "package_path": null, "package_sha256": null }
  },
  "integrity": {
    "checksums_path": "dist/release/checksums/",
    "release_certificate_path": null,
    "notes": "Release certificate is filled by REL-4; may be null until then."
  }
}
```

### Field rules

| Field group | Rule |
|-------------|------|
| `product.release_id` | Prefer binding to existing `release.lock.json` `release_id` when desktop artifacts exist (same identity vocabulary). |
| `core_artifacts.*` | Paths are **references** into `dist/artifacts/` or `dist/runtime_bundle/` — never copies of science source trees. |
| `witnesses` | Point at artifacts already produced by BUILD_GRAPH; do not invent parallel hashes. |
| `platforms.*` | Start as `absent` after artifact build; REL-2 builders flip to `packaged` and fill package path/hash. |
| `architecture` | Records **architecture lineage** (Runtime 1.0, etc.), not a claim that digests are eternal. |

### Relationship to existing witnesses

| Existing | Relationship |
|----------|----------------|
| `release.lock.json` | Product identity for desktop artifact state; primary `release_id` source |
| FPR | Frontend tree provenance — referenced, not rewritten by Release Engineering |
| TER | Tauri embed stamp — referenced when desktop shell exists |
| Cosmology bundle provenance | Bundle SHA authority |
| UAEC / Runtime Bundle manifests | Assembly integrity |
| `runtime_certification.json` | Runtime architecture/instance gate — prerequisite evidence for a release, not the Release Certificate itself |
| Frozen `contract/release/*` | Historical remnants — **not** the REL-1B live emitter; do not silently revive as dual authority |

---

## 2. Platform Builder Contract

### Future entry points (REL-2 — not created now)

| Script | Platform |
|--------|----------|
| `scripts/build/build_windows_release.py` | Windows |
| `scripts/build/build_linux_release.py` | Linux |
| `scripts/build/build_macos_release.py` | macOS |
| `scripts/build/build_android_release.py` | Android |
| `scripts/build/build_ios_release.py` | iOS |

These scripts **do not exist** in this phase. The names are reserved interface contracts.

### Permanent boundary law

**Platform builders are packaging functions, not scientific functions.**

#### MAY

- Wrap already-certified artifacts  
- Copy files from `dist/artifacts/` / `dist/runtime_bundle/` / staged Expo assets  
- Create native metadata (`.desktop`, Info.plist, AndroidManifest, shortcuts)  
- Create installers / AppImages / DMGs / APK/AAB / IPA  
- Sign packages (when REL signing strategy is implemented)  
- Write **platform package manifests** and update package hashes in release evidence  
- Fail closed if required witnesses are missing or digests mismatch  

#### MUST NOT

- Rebuild Calendar WASM  
- Regenerate Cosmology / Pyodide bundles  
- Regenerate or mutate Runtime Bundle contents  
- Run scientific calculations or Event Resolver  
- Modify `contract/freeze` or temporal contracts  
- Invent a second artifact authority under `installer/` source trees  
- Call Calendar/COSMOLOGY Python as part of packaging  

### Prerequisite

Every platform builder **requires** a prior successful `build_project.py` artifact set (or an explicitly pinned, already-certified artifact snapshot). Builders never become a substitute for BUILD_GRAPH.

---

## 3. Release Directory Architecture

### Separation of concerns

| Directory | Meaning |
|-----------|---------|
| `dist/artifacts/` | **What Orae is** — certified internal products from BUILD_GRAPH |
| `dist/runtime_bundle/` | Canonical Executable Runtime Bundle (artifact-class payload) |
| `dist/packages/` | **How users receive it** — platform packages (REL-2+) |
| `dist/release/` | **Proof of what happened** — manifests, certificates, checksum indexes (REL-3/4) |

### Designed layout (future)

```text
dist/
├── artifacts/                    # BUILD_GRAPH authority (exists today)
│   ├── wasm/
│   ├── pyodide/
│   ├── unified/
│   ├── frontend/
│   └── desktop/
│
├── runtime_bundle/               # Canonical RB (exists today)
│
├── packages/                     # Reserved today; populated by REL-2
│   ├── windows/
│   │   └── OraeAevara-<version>-windows.<ext>
│   ├── linux/
│   ├── macos/
│   ├── android/
│   └── ios/
│
├── release/                      # Evidence plane (REL-3/4; not created yet)
│   ├── release_manifest.json
│   ├── release_certificate.json
│   └── checksums/
│
└── ci/                           # Build/validation reports (exists)
```

### Notes on current `dist_layout.py`

Today reserves:

- `dist/packages/installer/`  
- `dist/packages/portable/`  

**Design decision for REL-2:** evolve package landing to **per-platform directories** (`windows/`, `linux/`, …) as above. The older `installer/` / `portable/` slots remain historical placeholders until builders land; REL-2 must not invent a parallel root outside `dist/`.

### Consumer rule

```text
dist/packages/*  and  dist/release/*
    are consumers of dist/artifacts/* + dist/runtime_bundle/*
    never producers of science
```

---

## 4. Release Certification Model

### Distinction (from Runtime)

| Concept | Meaning |
|---------|---------|
| **Architecture identity** | Runtime 1.0 / Calendar 1.0 / COSMOLOGY frozen lineage |
| **Artifact instance** | Digests of a specific `build_project.py` output |
| **Release instance** | Platform packages + release manifest built from a specific artifact instance |

A **Release Certificate** is not the eternal identity of Orae.  
It proves:

> These packages were produced from this certified artifact state.

### Provenance chain

```text
COSMOLOGY / CALENDAR / Runtime contracts
        │
        ▼
build_project.py  →  Core artifacts + witnesses
        │
        ▼
Runtime certification (architecture/instance gate)
        │
        ▼
Platform builders (REL-2)  →  dist/packages/<platform>/
        │
        ▼
release_manifest.json (aggregates artifact + package digests)
        │
        ▼
release_certificate.json (REL-4)
```

### Certificate conceptual contents

```text
Release Certificate
├── Product version / release_id
├── Architecture lineage
│   ├── Runtime Architecture 1.0
│   ├── Calendar Architecture 1.0
│   └── COSMOLOGY frozen lineage
├── Artifact instance digests (core_artifacts)
├── Runtime certification reference (PASS + path)
├── Platform package hashes (windows/linux/macos/android/ios as present)
└── Build provenance
    ├── build_command
    ├── BUILD_GRAPH reference
    └── timestamps
```

### Relationship to `release.lock`

| Artifact | Role |
|----------|------|
| `release.lock.json` | Desktop **product** identity from BUILD_GRAPH |
| `release_manifest.json` | Multi-platform **release** description |
| `release_certificate.json` | Attestation that packages match the declared artifact state |

`release.lock.release_id` should feed `release_manifest.product.release_id` when desktop is part of the release. Mobile-only releases may define an equivalent binding over Runtime Bundle + Expo asset digests (REL-2 mobile contract).

### Non-goals for this certificate

- Does not replace Runtime certification  
- Does not freeze science  
- Does not claim digests never change across rebuilds  

---

## 5. REL-2 Builder Interface Contracts

### Windows — `build_windows_release.py`

| | |
|--|--|
| **Input** | `dist/artifacts/desktop/` (exe + staged tree + `release.lock.json` + embedded frontend/RB) |
| **Optional seed** | `packaging/windows/OraeAevara.ico` |
| **Output** | `dist/packages/windows/OraeAevara-<version>-windows.<ext>` (+ platform manifest sidecar) |
| **May** | Inno/NSIS/MSI/portable ZIP wrapping; shortcuts metadata; signing later |
| **Must not** | Rebuild WASM/Cosmology/RB |

### Linux — `build_linux_release.py`

| | |
|--|--|
| **Input** | `dist/artifacts/frontend/` + `dist/runtime_bundle/` (and/or desktop Linux binary when/if produced) |
| **Output** | `dist/packages/linux/` (AppImage and/or Flatpak, etc.) |
| **May** | Desktop entry, AppStream metadata, signing later |
| **Must not** | Rebuild science; restore V1 archived templates as authority without redesign |

### macOS — `build_macos_release.py`

| | |
|--|--|
| **Input** | Desktop/macOS Tauri artifacts under `dist/artifacts/desktop/` (when macOS host produces them) |
| **Output** | `dist/packages/macos/` (`.app` / `.dmg`) |
| **May** | Bundle metadata; notarization **strategy** later (REL-1E/REL-4) |
| **Must not** | Rebuild science |

### Android — `build_android_release.py`

| | |
|--|--|
| **Input** | Staged Expo assets (`AstroApp/assets/` including Runtime Bundle mirror) produced by BUILD_GRAPH mobile stages |
| **Output** | `dist/packages/android/` (APK/AAB) |
| **May** | Invoke EAS/local Gradle as a **packaging** step over staged assets |
| **Must not** | Regenerate Calendar/Cosmology; treat EAS as a second BUILD_GRAPH |

### iOS — `build_ios_release.py`

| | |
|--|--|
| **Input** | Same Expo/Runtime Bundle staged assets |
| **Output** | `dist/packages/ios/` (IPA / App Store package) |
| **May** | Xcode/EAS packaging over staged assets |
| **Must not** | Rebuild science |

### Shared preflight (all builders)

Before packaging, each builder should verify (conceptually):

1. Required input paths exist  
2. Declared digests match witnesses (`release.lock` / FPR / RB manifest as applicable)  
3. Runtime certification is PASS if the release claims certified artifacts  
4. Fail closed on mismatch  

---

## 6. BUILD_GRAPH future extension (design only — do not rewrite yet)

### Current conceptual graph

```text
COSMOLOGY
    ↓
CALENDAR
    ↓
Runtime
    ↓
BUILD_GRAPH / build_project.py
    ↓
Artifact Layer (wasm, pyodide, UAEC, RB, frontend, desktop)
```

### Required documentation updates (REL-1 later docs polish / REL-2 prelude)

`BUILD_GRAPH.md` should eventually:

1. Document **Runtime Bundle** as a first-class stage (already live in `build_project.py`).  
2. Document default **Runtime certification** and artifact verify post-steps (or document skip env vars honestly).  
3. Add a **consumer extension** section:

```text
Artifact Layer
    ↓
Platform shells (desktop today; mobile packaging REL-2)
    ↓
Packages (dist/packages/)
    ↓
Release evidence (dist/release/)
    ↓
Distribution
```

4. State explicitly: packaging stages are **extensions that consume** BUILD_GRAPH outputs — they are not a second graph.

### Forbidden

| Document | Status |
|----------|--------|
| `INSTALLER_BUILD_GRAPH.md` | **Must never exist** as authority |
| `RELEASE_BUILD_GRAPH.md` | **Must never exist** as authority |

Release Engineering **extends** BUILD_GRAPH. It does **not** replace it.

---

## 7. Explicit non-goals (this phase)

REL-1B did **not**:

- Create installers or package builders  
- Modify `build_project.py` or `buildlib`  
- Modify Runtime Bundle, Calendar, or COSMOLOGY  
- Modify scientific models or `contract/freeze`  
- Create GitHub workflows or signing automation  
- Create `dist/release/` or populate `dist/packages/`  
- Rewrite `BUILD_GRAPH.md` (only specified required future changes)  
- Resurrect Installer Pipeline V1  

---

## 8. Files created

| File | Role |
|------|------|
| `docs/development/REL_1B_RELEASE_CONTRACT_DESIGN.md` | This constitution |

## 9. Files modified

**None.**

---

## 10. Integrity confirmation

| Asset | Status |
|-------|--------|
| Runtime | **UNCHANGED** |
| Bundle | **UNCHANGED** |
| Calendar | **UNCHANGED** |
| COSMOLOGY | **UNCHANGED** |
| Scientific behavior | **UNCHANGED** |
| Installer V2 | **NOT CREATED** |
| Release builders | **NOT CREATED** |
| Build authority | **UNCHANGED** |

---

## REL-2 readiness

| Prerequisite | Status |
|--------------|--------|
| Release manifest schema concept | **Defined** |
| Platform builder MAY/MUST NOT laws | **Defined** |
| `dist/packages` + `dist/release` roles | **Defined** |
| Release certificate concept | **Defined** |
| Per-platform I/O contracts | **Defined** |
| Single-graph extension rule | **Defined** |

**REL-2 may begin** implementing platform builders that obey these contracts.

REL-2 must still:

- Consume `build_project.py` outputs  
- Write only under `dist/packages/<platform>/`  
- Leave science and Runtime Bundle assembly to BUILD_GRAPH  

---

## Success criteria checklist

| Criterion | Met? |
|-----------|------|
| `release_manifest` schema exists (design) | **Yes** |
| Package boundary defined | **Yes** |
| Platform builder rules exist | **Yes** |
| Release certificate concept exists | **Yes** |
| `dist/packages` architecture defined | **Yes** |
| REL-2 builder inputs/outputs documented | **Yes** |
| BUILD_GRAPH future extension documented | **Yes** |
| No executable release infrastructure added | **Yes** |

---

## Next phase

**REL-2 — Platform Builders**  
Implement individual packaging scripts that wrap certified artifacts, starting with Windows if that is the primary ship vehicle, each independently testable, none allowed to rebuild science.
