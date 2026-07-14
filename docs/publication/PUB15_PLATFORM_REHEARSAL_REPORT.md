# PUB-1.5 Platform Artifact Realization Report

**Date:** 2026-07-13  
**Publisher:** Alien-Archaean Compositor · **Author:** Owen Archaea  
**Release:** `OraeAevara-1.0.1`  
**Snapshot:** `3c1b2dbcce93bc08104bcf813c507caf437a5ca14f6033eab000675e2812cd23`  
**Candidate:** `dist/release/candidates/OraeAevara-1.0.1`

## Platform results

| Platform | Artifact | Result |
|----------|----------|--------|
| Windows | ZIP/Installer | **produced** — portable ZIP + NSIS installer; SHA-256 verified; portable archive extracts |
| Linux | AppImage/Flatpak | **skipped** — WSL Ubuntu reachable; `appimagetool` present; Rust/cargo + webkit2gtk absent for Tauri ELF. No fake success. `ubuntu-latest` CI would solve this |
| macOS | DMG | **readiness_only** — snapshot resolver + REL macOS consumer / DMG path validated; no host toolchain |
| Android | APK/AAB | **produced** — real local `assembleRelease` + `bundleRelease`; BUILD_GRAPH registered; Snapshot pinned; REL packaged both `.apk` and `.aab` |
| iOS | IPA | **readiness_only** — EAS iOS profiles + REL IPA consumer validated; requires macOS/Xcode/Apple Developer |

## Science authority (byte-identical)

| Digest | Before / After |
|--------|----------------|
| Runtime Bundle | `05af178437f055f2a3c3d74053810f27716946855795325882fef8791bd13064` |
| Calendar | `0c2a176766235fe2b620d2defff4ff02f4beb7b11597b8f43c56c65f989eac81` |
| COSMOLOGY | `dfed3a24702fb26e6b9ba3b3f6affd6d4f497e359e6ea759ff63f59e5cc0d61b` |
| UAEC | `784c6b64f2f720ffd3607208d186d29b4c208ad5dec918d1682fea21c6328b3e` |

Match: **True** (unchanged across rehearsal)

## Package checksums (`checksums/SHA256SUMS`)

| Package | SHA-256 |
|---------|---------|
| `OraeAevara-1.0.1-windows-installer.exe` | `a4f313ae17559a0d39bbc78995dd5d5624ff7b094175d058dcca5b9cc2ddff6b` |
| `OraeAevara-1.0.1-windows-portable.zip` | `91b4ea600759cad5a167c2402a39bc3dfc994f79c94e9606b05d71f95de9605c` |
| `OraeAevara-1.0.1.aab` | `521f3254588a7367fcec296a2810f8d85ee84eb2fee429141a4375e406743006` |
| `OraeAevara-1.0.1.apk` | `77d3554382b368306f3d884d7e087201242261e03818bfd9c60d1269f4eb24ee` |

## Evidence chain

Package → Platform Artifact → Release Snapshot → Runtime Bundle → Calendar / COSMOLOGY / UAEC  
Unsigned (`signatures/` placeholder only). Fail-closed binding checks passed.

## Android production notes

Flow used (existing Phase C/D — not a second pipeline):

1. `stage_mobile_wasm.py`
2. Local Expo/Android gradle `assembleRelease` + `bundleRelease`
3. BUILD_GRAPH `register_android_application_package`
4. Snapshotter recorded `platform_artifacts.android.application_package`
5. REL `build_android_apk` / `build_android_aab`
6. Release Candidate assembly + evidence

Metro blockers fixed for mobile bundling (host/bundler only; science unchanged):

- `node:*` stubs for Android/iOS in `AstroApp/metro.config.js`
- `loadPyodide.native.ts` / `mountCosmology.native.ts` (avoid Node `pathToFileURL` dynamic import)
- Short `GRADLE_USER_HOME=C:\g\oa` to avoid Windows MAX_PATH under nested caches

Release APK/AAB signed with **debug keystore only** (rehearsal — not Play production).

## Environment requirements discovered

- **Windows:** Available on this host (Tauri PE → ZIP/Installer).
- **Android:** JDK 21, Android SDK, Node/Expo, local `AstroApp/android` gradle project, WASM staging. Prefer short `GRADLE_USER_HOME`. Debug keystore only here; production keystore in PUB-2.
- **Linux / WSL:** Ubuntu distro present; `appimagetool` at `/home/omar/bin/appimagetool`; missing `rustc`/`cargo` and likely webkit2gtk for Tauri. GitHub Actions `ubuntu-latest` recommended for ELF → AppImage → Flatpak.
- **macOS:** Requires macOS host + Xcode/Tauri + codesign/notary.
- **iOS:** Requires macOS + Xcode + Apple Developer account + provisioning / EAS credentials.
- **CI:** Linux desktop + (optional) macOS runners; Android can stay local or use EAS.

## Tests run

- `tests/release/test_android_artifacts.py` — 4 passed
- `tests/release/test_phase_d_platform_matrix.py` — passed
- `tests/release/test_phase_f_certification.py` — passed
- `tests/release/test_rel_platform_expansion.py` — passed

## Ready for PUB-2 signing

| Artifact | Ready to sign? |
|----------|----------------|
| Windows portable ZIP | Yes (this RC) |
| Windows installer | Yes (this RC) |
| Android APK | Yes for rehearsal signing; needs **production** keystore for stores |
| Android AAB | Yes for rehearsal signing; needs **production** keystore for Play |
| Linux AppImage/Flatpak | No — need Linux CI/host with Tauri deps |
| macOS DMG | No — need macOS + Xcode |
| iOS IPA | No — need macOS + Apple Developer |

## Still need another machine / CI

- Certified Linux ELF + AppImage/Flatpak
- Certified macOS `.app` + DMG
- Certified iOS IPA
- Production Android signing identity (optional EAS production profile)

## Non-goals honored

No production signatures · No GitHub publication · No Play/App Store upload · No science mutation · No fake Linux/macOS/iOS success
