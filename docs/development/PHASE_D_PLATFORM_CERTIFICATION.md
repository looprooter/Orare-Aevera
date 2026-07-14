# Phase D — Platform Certification Evidence

| Field | Value |
|-------|-------|
| **Program** | BUILD_GRAPH Platform Artifact Realization |
| **Phase** | Phase D — Native Platform Artifact Production & Certification |
| **Date** | 2026-07-13 |
| **Host audited** | Windows (`win32`) |
| **Prerequisites** | Phase A–C · Phase E · REL-3A–3F |

---

## 0. Law (unchanged)

```text
BUILD_GRAPH produces certified platform adapters.
Snapshotter records certified artifacts.
REL packages certified artifacts.
Users receive platform distributions.
```

One Runtime Bundle. One Calendar. One COSMOLOGY. One UAEC.  
Only the host changes.

---

## 1. What Phase D delivered

| Component | Path / role |
|-----------|-------------|
| Native production orchestration | `buildlib/platform_native.py` |
| Phase D CLI | `scripts/build/produce_native_platform_artifacts.py` |
| Host-gated `build_project` emit | `scripts/build/build_project.py` (no longer hard-requires Windows on every OS) |
| Capability matrix honesty | Mobile “available” only when APK/AAB/.app/IPA sources exist |
| Validation matrix | `tests/release/test_phase_d_platform_matrix.py` |

### Desktop (D-A / D-B)

| Platform | Producer path | Native compile |
|----------|---------------|----------------|
| Windows | `emit_windows_desktop_shell` after Tauri stage | Host-native Tauri on `win32` |
| Linux | `emit_linux_desktop_shell` after Tauri ELF / `ORAE_LINUX_DESKTOP_SHELL` | Host-native Tauri on Linux; CI/env inject elsewhere |
| macOS | `emit_macos_application_bundle` after Tauri `.app` / env | Host-native Tauri on Darwin; CI/env inject elsewhere |

### Mobile (D-C / D-D)

| Platform | Producer path | Compile |
|----------|---------------|---------|
| Android | `register_android_application_package` + EAS/env discovery | Expo/EAS out-of-band → register into BUILD_GRAPH |
| iOS | `register_ios_application_package` + EAS/env discovery | Expo/EAS/Xcode out-of-band → register into BUILD_GRAPH |

BUILD_GRAPH **does not** invoke Gradle/Xcode. REL **does not** compile hosts.

---

## 2. Platform matrix (this host)

| Platform | Artifact | Package (REL) | Certified emit on this host | Notes |
|----------|----------|---------------|----------------------------|-------|
| Windows | `desktop_shell` (.exe) | ZIP / Installer | **Yes** (when Tauri staged) | Production path proven |
| Linux | `desktop_shell` (ELF) | AppImage / Flatpak | **Path certified** (injected ELF fixtures) | Real ELF requires Linux host / CI |
| macOS | `application_bundle` (.app) | DMG | **Path certified** (injected Mach-O fixtures) | Real `.app` requires macOS host / CI |
| Android | `application_package` (APK/AAB) | APK / AAB | **Path certified** (registered fixtures) | Real packages via Expo/EAS then register |
| iOS | `application_package` (.app/IPA) | IPA | **Path certified** (registered fixtures) | Real packages via EAS/Xcode then register |

Snapshot IDs and live SHAs are host/build-local; see `dist/artifacts/platforms/platform_artifact_index.json` after a production run.

---

## 3. Authority verification

| Authority | Status |
|-----------|--------|
| BUILD_GRAPH science planes | Unchanged by Phase D producers |
| Runtime Bundle digest | Asserted before==after in emit / produce / matrix tests |
| Calendar WASM | Unchanged |
| COSMOLOGY | Unchanged |
| UAEC | Unchanged |
| Cross-platform fallback | Forbidden (capability gates fail closed) |
| REL compile inversion | Not introduced |

---

## 4. Tests executed

```text
tests/release/test_phase_d_platform_matrix.py
tests/build/test_platform_matrix.py
tests/build/test_platform_artifacts.py
tests/release/test_android_artifacts.py
tests/release/test_ios_artifacts.py
tests/release/test_rel_platform_expansion.py
```

Coverage includes:

- All five roles resolve after emit
- Runtime Bundle identity shared across platforms
- Digest tamper fail-closed
- Wrong-platform fail-closed
- REL packaging of all five without science mutation
- Host require-flags exclusivity

---

## 5. Remaining work (Phase F / CI)

Explicitly **not** Phase D:

- Native CI matrix runners (Linux, macOS, Android, iOS)
- Reproducible signed builds
- Authenticode / Developer ID / notarization
- Android keystore / Play App Signing
- iOS certificates / provisioning / App Store upload
- Store delivery pipelines
- Final release-candidate product seal

---

## 6. Completion criteria assessment

| Criterion | Status |
|-----------|--------|
| BUILD_GRAPH can emit all five roles | **Met** (host-gated + inject/register) |
| Snapshotter pins `platform_artifacts.*` | **Met** |
| REL packages all five | **Met** (REL-3 + Phase D-F matrix) |
| Same Runtime Bundle everywhere | **Met** (fail-closed binding) |
| Science singularity | **Met** |

Phase D establishes that Orae is a scientifically certified runtime that **can inhabit** every major computing platform. Filling every row with native CI binaries on every runner is Phase F operationalization, not a new architecture.
