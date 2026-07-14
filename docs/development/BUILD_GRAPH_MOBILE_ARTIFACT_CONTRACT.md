# BUILD_GRAPH Mobile Platform Artifact Contract — Phase C

| Field | Value |
|-------|-------|
| **Program** | BUILD_GRAPH Platform Artifact Expansion |
| **Phase** | Phase C — Android & iOS Platform Artifact Contract + Scaffolding |
| **Status** | Complete (contract + scaffolding only) |
| **Authority** | `BUILD_GRAPH_PLATFORM_ARTIFACT_CONTRACT_DESIGN.md` · Phase B desktop layer |
| **Prerequisites** | Phase A · Phase B.1 |
| **Date** | 2026-07-13 |
| **Constraint** | No APK/IPA builds · No signing · No store upload · No science changes |

---

## 0. Inherited law (frozen)

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes certified artifacts.
Platform builders wrap certified platform artifacts.
Platform builders never rebuild science.
```

Mobile joins as **additional consumers** of the same certified Orae Runtime state.

### Unchanged

| Plane | Status |
|-------|--------|
| Runtime Bundle | Unchanged — one shared certified Runtime |
| Calendar WASM | Unchanged |
| COSMOLOGY | Unchanged |
| UAEC | Unchanged |
| Frontend science/runtime behavior | Unchanged |
| Snapshot schema id | `orae.release_snapshot/v1` (additive only) |
| `scripts/releng/common/` authority | Consumer foundation — unchanged |

---

## 1. Philosophy

Mobile packages are **not** desktop launchers.

They are **platform hosts**:

```text
Android/iOS Native Shell
        │
        ▼
Orae Runtime Interface
        │
        ▼
Certified Runtime Bundle
```

A mobile artifact may **package / embed / reference / bootstrap** the Runtime Bundle.

It must **never** create:

- an Android Runtime Bundle
- an iOS Runtime Bundle
- an Android Calendar
- an iOS COSMOLOGY
- a mobile-only science pipeline

---

## 2. Artifact roles

Canonical namespace (Phase B):

```text
core_artifacts.platform_artifacts.<platform>.<kind>
```

| Role ID | Kind | Not allowed naming |
|---------|------|--------------------|
| `android.application_package` | `application_package` | ~~`android.desktop_shell`~~ |
| `ios.application_package` | `application_package` | ~~`ios.desktop_shell`~~ |

Desktop roles remain:

- `windows.desktop_shell`
- `linux.desktop_shell`
- `macos.application_bundle`

---

## 3. On-disk layout

```text
dist/artifacts/platforms/
├── android/
│   └── application_package/
│       ├── OraeAevara.apk          (optional)
│       ├── OraeAevara.aab          (optional)
│       ├── bundle_manifest.json
│       └── platform_artifact_provenance.json
│
└── ios/
    └── application_package/
        ├── OraeAevara.app/         (optional directory)
        ├── OraeAevara.ipa          (optional)
        ├── bundle_manifest.json
        └── platform_artifact_provenance.json
```

Science planes stay under `dist/artifacts/{wasm,pyodide,unified,frontend}` and `dist/runtime_bundle/`.

---

## 4. Metadata schemas

### Android (`android.application_package`)

```json
{
  "platform": "android",
  "kind": "application_package",
  "architecture": "arm64|multi",
  "path": "dist/artifacts/platforms/android/application_package/",
  "manifest_path": ".../bundle_manifest.json",
  "manifest_sha256": "<hex>",
  "artifacts": {
    "apk": { "path": "...", "sha256": "<hex>" },
    "aab": { "path": "...", "sha256": "<hex>" }
  },
  "builder": {
    "name": "build_android_release.py",
    "module": "BUILD_GRAPH.platform.android"
  },
  "provenance_ref": ".../platform_artifact_provenance.json",
  "runtime_bundle_sha256": "<hex>",
  "optional": true
}
```

At least one of `apk` / `aab` should be present when the package is emitted. Both may be present.

### iOS (`ios.application_package`)

```json
{
  "platform": "ios",
  "kind": "application_package",
  "architecture": "arm64",
  "path": "dist/artifacts/platforms/ios/application_package/",
  "manifest_path": ".../bundle_manifest.json",
  "manifest_sha256": "<hex>",
  "artifacts": {
    "app": { "path": "...", "manifest_sha256": "<hex>" },
    "ipa": { "path": "...", "sha256": "<hex>" }
  },
  "builder": {
    "name": "build_ios_release.py",
    "module": "BUILD_GRAPH.platform.ios"
  },
  "provenance_ref": ".../platform_artifact_provenance.json",
  "runtime_bundle_sha256": "<hex>",
  "optional": true
}
```

At least one of `app` / `ipa` should be present when emitted.

### Bundle manifest

Uses existing `orae.platform_bundle_manifest/v1` (file inventory + `tree_sha256` / nested file digests). Mobile packages always pin via `manifest_sha256` at the package-root level.

---

## 5. Mobile Runtime boundary

### Mobile wrapper owns

- lifecycle
- permissions
- UI bridge
- native APIs
- rendering surface

### Mobile wrapper consumes (same as desktop)

- Runtime Bundle
- Calendar WASM
- COSMOLOGY
- UAEC
- Frontend

### Forbidden

| Forbidden | Why |
|-----------|-----|
| Rebuild Runtime Bundle | Science authority is BUILD_GRAPH Runtime stage |
| Embed alternate science digests | Breaks certification |
| Modify Calendar / COSMOLOGY | Parallel science |
| Bypass Runtime certification | Packaging track law |
| Call Release Engineering / create ZIP-AppImage-DMG | Wrong layer |

---

## 6. BUILD_GRAPH responsibility

| Identity | Module |
|----------|--------|
| `BUILD_GRAPH.platform.android` | Android adapter emission |
| `BUILD_GRAPH.platform.ios` | iOS adapter emission |

### Allowed (future native implementation)

- Compile native wrappers
- Assemble APK/AAB inputs
- Assemble iOS `.app` / IPA inputs
- Emit provenance + bundle manifests

### Forbidden (this phase and forever for this layer)

- App Store / Play Store upload
- Signing services / key management
- CI publishing
- Platform package manifests under `dist/release/platforms/` (REL owns those)

Phase C scaffolding **registers roles and validates metadata**. It does **not** compile APKs/IPAs.

---

## 7. Host capability

| Host | Typical emitters |
|------|------------------|
| Windows | `windows.desktop_shell`; `android.application_package` (when Android SDK present) |
| macOS | `macos.application_bundle`; `ios.application_package` (when Xcode present) |
| Linux | `linux.desktop_shell`; `android.application_package` (when Android SDK present) |

Cross-host emission only when explicitly configured (env / injected sources). Missing mobile platforms do **not** invalidate a snapshot.

---

## 8. Snapshot integration

Additive under `orae.release_snapshot/v1`:

```text
core_artifacts.platform_artifacts.android.application_package
core_artifacts.platform_artifacts.ios.application_package
```

Rules:

1. Mobile entries are **optional**.
2. Digests participate in snapshot ID when present.
3. Hash verification fail-closed.
4. Legacy Windows `desktop_shell` compatibility unchanged.
5. Flat/nested Windows conflict still fail-closed.
6. Snapshotter never invents mobile artifacts.

### Packaging capability (generalized)

```text
Packaging-capable for platform P iff:
  required platform artifact role for P exists
  AND digests match on disk
  AND platform field matches P
  AND kind field matches required kind
  AND Runtime certification satisfies the packaging track
```

| Builder | Requires | Rejects |
|---------|----------|---------|
| Android (future REL) | `android.application_package` | Windows/Linux/macOS/iOS roles |
| iOS (future REL) | `ios.application_package` | everything else |

---

## 9. Signing & distribution boundary

Deferred to REL-1E / later release infrastructure:

- Android signing keys / Play App Signing
- iOS provisioning profiles / certificates
- App Store Connect / Play Console upload
- Notarization equivalents

Phase C creates the **artifact contract only**.

---

## 10. Scaffolding map

| Path | Role |
|------|------|
| `buildlib/platform_mobile.py` | Roles, paths, metadata builders, validation hooks |
| `scripts/build/build_android_release.py` | Thin BUILD_GRAPH stub (register/validate; no APK compile) |
| `scripts/build/build_ios_release.py` | Thin BUILD_GRAPH stub (register/validate; no IPA compile) |
| `scripts/releng/mobile/android.py` | Future REL Capability Gate scaffolding |
| `scripts/releng/mobile/ios.py` | Future REL Capability Gate scaffolding |

---

## 11. Testing strategy

| Class | Intent |
|-------|--------|
| Role resolution | Snapshot resolves `android` / `ios` application_package |
| Metadata validation | Required fields / nested artifact digests |
| Hash mismatch | Fail closed |
| Missing artifact | Snapshot valid; packaging capability false |
| Authority | Runtime / Calendar / COSMOLOGY bytes unchanged by mobile scaffolding |

---

## 12. Explicit non-goals

- Build APKs / AABs / IPAs / `.app` trees via Gradle/Xcode in this phase
- Introduce Flutter / React Native / alternate host stacks as authority
- Signing, store publishing, CI release automation
- Mobile-only science assets
- Schema bump to snapshot v2

---

## 13. Remaining work after Phase C

1. Native Android adapter implementation (Expo/Gradle — TBD by Runtime interface)
2. Native iOS adapter implementation (Xcode — TBD by Runtime interface)
3. Signing infrastructure (REL-1E)
4. Store publishing
5. Mobile release rehearsal
6. Native Linux/macOS desktop validation (from Phase B)

---

## 14. Success condition

Phase C is complete when Android and iOS exist as **formally defined** BUILD_GRAPH platform artifact consumers using the **same Runtime Bundle authority model** as Windows/Linux/macOS, without creating any parallel science or release pipeline.
