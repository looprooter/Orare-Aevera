# Orae Aevara v1.0.1 — Release Notes

**Product release:** 1.0.1 · **Engine contract:** v1 · **WASM engine:** 1.0.0  
**Certified calendar artifact:** calendar_v1-1-1

---

## Overview

The first certified cross-platform release of **Orae Aevara** — a deterministic, offline-first Aevaran Observatory and Calendar application built on **Engine Contract v1** and a **universal WASM production runtime**.

---

## Highlights

- **Universal WASM runtime** — production execution via bundled `engine.wasm` on all platforms
- **Sealed desktop installers** — embedded Tauri binary + static frontend; no Python or npm at runtime
- **Offline-first** — no network, no local server, no developer toolchain required for end users
- **Certified calendar artifact** — frozen `calendar_v1-1-1` (444 dynamic month panels)
- **Release certification** — signed manifest, offline seal verification, CI release gate
- **Cross-platform** — Windows, Linux, Android, iOS release artifacts

---

## What is included

| Component | Description |
|-----------|-------------|
| **Windows** | `OraeAevara_Setup.exe` installer + `OraeAevara_Portable.zip` |
| **Linux** | AppImage / Flatpak with embedded Tauri + WASM |
| **Android** | Release APK/AAB with bundled `engine.wasm` |
| **iOS** | Release IPA with bundled `engine.wasm` |
| **Desktop runtime** | `tauri/OraeAevara[.exe]` + `frontend/dist/` + `engine.wasm` |
| **Integrity** | `release_manifest.json`, `signature.txt`, `OFFLINE_ONLY.flag` |
| **Certification** | `release_certification.json`, `RELEASE_REPORT.md` |

---

## System requirements (end user)

| Platform | Requirements |
|----------|--------------|
| **Windows** | Windows 10+ (64-bit), ~200 MB disk |
| **Linux** | x86_64, FUSE for AppImage |
| **Android / iOS** | Standard device requirements for signed release builds |

No Python, Node.js, Rust, Poetry, or internet connection required for normal use.

---

## Quick start

### Windows

1. Run `OraeAevara_Setup.exe` or extract `OraeAevara_Portable.zip`
2. Launch **Orae Aevara** from Start Menu or `OraeAevara.exe`
3. Observatory opens in a native offline window

### Linux

1. Run the AppImage or install the Flatpak bundle
2. Launch **Orae Aevara**

### Mobile

1. Install the release APK (Android) or IPA (iOS) from GitHub Releases
2. Launch the app — runs fully offline

---

## Architecture (production)

```
UI → engine.wasm → Engine Contract v1 → COSMOLOGY + CALENDAR
```

See [README.md](../README.md) for development vs production diagrams.

---

## Known limitations

- **Code signing** — executables may not be Authenticode/notarized in v1.0.1
- **SmartScreen / Gatekeeper** — unsigned builds may show first-run security prompts
- **WASM golden replay** — production WASM executes certified golden outputs for Contract v1 operations

---

## Certification

This release is certified when:

- `dist/release/release_certification.json` reports `"certified": true`
- `ci_release_gate.py` passes all required stages
- Offline seal verification passes

Build and verify:

```bash
poetry run python scripts/build_release_all.py
poetry run python scripts/verify_release_offline_seal.py --write-report --strict
poetry run python scripts/ci_release_gate.py --skip-build
```

---

## Support

See [README_FIRST_RUN.md](../README_FIRST_RUN.md) for end-user and developer guidance.

Historical packaging evolution: [ARCHITECTURE_HISTORY.md](ARCHITECTURE_HISTORY.md).
