# BUILD_GRAPH Platform Artifact Implementation — Phase E

| Field | Value |
|-------|-------|
| **Program** | BUILD_GRAPH Platform Artifact Expansion |
| **Phase** | Phase E — Platform Artifact Layer Completion & Build Matrix Expansion |
| **Status** | Complete |
| **Prerequisites** | Phase A · Phase B.1 · Phase C |
| **Date** | 2026-07-13 |

---

## 0. Law

```text
BUILD_GRAPH produces certified platform adapters.
Release Engineering packages them.
Neither creates science.
```

One Runtime Bundle. Many certified platform hosts.

---

## 1. Producer answers

| Question | Module |
|----------|--------|
| Which artifacts can this **host** emit? | `buildlib/platform_matrix.py` · `inspect_platform_capabilities.py` |
| Which artifacts exist in this **snapshot**? | Snapshotter `platform_artifacts` collection |
| Can REL **package** platform P? | `releng.common.platform_capability` |

---

## 2. Canonical layout

```text
dist/artifacts/platforms/
├── windows/desktop_shell/OraeAevara.exe
├── linux/desktop_shell/OraeAevara
├── macos/application_bundle/OraeAevara.app/
├── android/application_package/{apk,aab,bundle_manifest.json}
├── ios/application_package/{.app,.ipa,bundle_manifest.json}
├── platform_artifact_index.json
└── platform_capability_matrix.json
```

Science planes unchanged under `wasm/`, `pyodide/`, `unified/`, `frontend/`, `dist/runtime_bundle/`.

---

## 3. Runtime interface contract

### Desktop

```text
Runtime Bundle → platform launcher → native OS window
```

Windows / Linux / macOS share the Tauri/WebView + `/assets/runtime_bundle` bootstrap.
Only the native host binary / `.app` wrapper differs.

### Mobile

```text
Runtime Bundle → mobile host → native application lifecycle
```

Mobile owns permissions, lifecycle, sensors, UI bridge.
Mobile does **not** own computation, calendar, or astronomy authority.

### Binding

Every platform artifact records:

- artifact digest **or** bundle `manifest_sha256`
- `runtime_bundle_sha256` (live Runtime Bundle manifest digest)
- provenance witness

`require_runtime_bundle_binding()` fails closed on mismatch.

---

## 4. Host capability matrix

Example (Windows host without Linux ELF):

```text
✓ windows.desktop_shell
✗ linux.desktop_shell
✗ macos.application_bundle
✗ android.application_package   (unless ORAE_ANDROID_APK/AAB or SDK)
✗ ios.application_package
```

CLI:

```bash
poetry run python scripts/build/inspect_platform_capabilities.py
poetry run python scripts/build/inspect_platform_capabilities.py --write --json
```

Emission:

```bash
poetry run python scripts/build/emit_platform_artifacts.py
# or via build_project.py after release.lock
```

Env injection (no silent fallback):

| Variable | Role |
|----------|------|
| `ORAE_LINUX_DESKTOP_SHELL` | Linux ELF/shebang |
| `ORAE_MACOS_DESKTOP_SHELL` | macOS binary / `.app` |
| `ORAE_ANDROID_APK` / `ORAE_ANDROID_AAB` | Android inputs |
| `ORAE_IOS_APP` / `ORAE_IOS_IPA` | iOS inputs |

---

## 5. Toolchain boundaries

| Platform | Toolchain (native) | BUILD_GRAPH emits | REL later |
|----------|--------------------|-------------------|-----------|
| Windows | Tauri · Rust · WebView2 | `OraeAevara.exe` | ZIP / installer |
| Linux | Tauri · Rust · GTK/WebKit | ELF `OraeAevara` | AppImage / Flatpak |
| macOS | Tauri · Rust · Xcode | `OraeAevara.app` | DMG / notarization |
| Android | SDK · host TBD | APK/AAB metadata | store tracks |
| iOS | Xcode · host TBD | `.app`/IPA metadata | App Store |

Signing and store upload remain **out of BUILD_GRAPH**.

---

## 6. Snapshot rules

Schema remains `orae.release_snapshot/v1`.

- Optional platforms OK
- Wrong-platform substitution fails (Capability Gate)
- Digest mismatch fails closed
- Snapshotter never invents artifacts
- Legacy `desktop_shell` ↔ `windows.desktop_shell` compatibility preserved

---

## 7. Unified emission API

```text
emit_platform_artifacts()     # Phase E canonical
emit_desktop_platform_artifacts()  # desktop-only wrapper
```

Authority check: Runtime Bundle digest before == after emission.

---

## 8. Remaining work (not Phase E)

- REL macOS DMG packaging
- REL Android / iOS packaging builders
- Signing / store delivery
- Native Linux/macOS/Android/iOS compile on CI hosts (Phase D validation)
- Final multi-platform certification sweep (Phase F)
