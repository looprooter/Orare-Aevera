# Orae Aevara — Public Release Checklist

**Phase:** 26D.3  
**Product release:** 1.0.1  
**Engine contract:** v1  
**WASM engine:** 1.0.0  
**Calendar artifact:** calendar_v1-1-1  
**Purpose:** Pre-flight checklist before publishing a certified release

Use this document as a gate before `git push` to a public remote and before creating GitHub Release `v1.0.1`.

---

## Release certification pipeline

Every public release must pass the **certification gate** in order:

| Step | Command | Output |
|------|---------|--------|
| 1. Build | `poetry run python scripts/build_release_all.py` | Platform artifacts under `dist/` |
| 2. Offline seal | `poetry run python scripts/verify_release_offline_seal.py --write-report --strict` | Validates `dist/release/` |
| 3. Reproducibility | `poetry run python scripts/verify_release_reproducibility.py` | Manifest stability |
| 4. CI gate | `poetry run python scripts/ci_release_gate.py --skip-build` | Staged certification |
| 5. Documentation | `poetry run python scripts/verify_documentation_sync.py` | Doc sync audit |

**Certification artifacts (required):**

- [ ] `dist/release/release_certification.json`
- [ ] `dist/release/RELEASE_REPORT.md`
- [ ] `dist/release/v1.0.1/manifest.json`
- [ ] `dist/release/v1.0.1/signature.txt`

Release is **certified** only when `release_certification.json` reports `"certified": true`.

---

## Repository

| Item | Status | Notes |
|------|--------|-------|
| **README.md** | ☐ Verify | Universal WASM architecture, sealed installers, certification pipeline |
| **README_FIRST_RUN.md** | ☐ Verify | Dev vs end-user modes; no production FastAPI path |
| **LICENSE** | ✓ Ready | Source-available, all-rights-reserved |
| **LICENSE.txt** | ✓ Ready | Mirrored for installer bundles |
| **Release notes** | ☐ Verify | [ORAE_AEVARA_v1_0_1_RELEASE.md](ORAE_AEVARA_v1_0_1_RELEASE.md) |
| **Architecture history** | ☐ Verify | [ARCHITECTURE_HISTORY.md](ARCHITECTURE_HISTORY.md) |
| **Third-party attribution** | ✓ Ready | [ORAE_AEVARA_THIRD_PARTY_LICENSES.md](ORAE_AEVARA_THIRD_PARTY_LICENSES.md) |
| **Documentation sync audit** | ☐ Run | `scripts/verify_documentation_sync.py` |
| **No secrets in tree** | ☐ Verify | Scan for `.env`, API keys, credentials |
| **No nested `.git`** | ✓ Resolved | `AstroApp/.git` removed in Phase 21.2 |

---

## Build and verification

| Item | Status | Notes |
|------|--------|-------|
| **build_release_all.py** | ☐ Run | Master release orchestrator |
| **verify_release_offline_seal.py** | ☐ Run | Offline seal + `--write-report` |
| **verify_release_reproducibility.py** | ☐ Run | Manifest reproducibility |
| **ci_release_gate.py** | ☐ Run | Full certification gate |
| **WASM engine built** | ☐ Verify | `dist/wasm/engine.wasm` |
| **Mobile WASM staged** | ☐ Verify | `AstroApp/assets/wasm/engine.wasm` |
| **Static frontend (release)** | ☐ Verify | `frontend/dist/` with WASM assets |
| **Tauri desktop bundle** | ☐ Verify | `dist/desktop-tauri/tauri/OraeAevara[.exe]` |
| **Windows installer** | ☐ Run (Windows host) | `scripts/build_windows_installer.py` |
| **Linux AppImage** | ☐ Run (Linux host) | `scripts/build_linux_release.py` |
| **Android release** | ☐ Run | `scripts/build_android_release.py` |
| **Release tree staged** | ☐ Verify | `dist/release/v1.0.1/` |

### Deprecated — do not use for v1.0.1 certification

| Deprecated approach | Replacement |
|---------------------|-------------|
| Legacy Windows release builder (pre-26D) | `build_release_all.py` |
| Legacy platform wrapper (`build_all_platforms.py`) | `build_release_all.py` |
| Legacy packaging manifest under `packaging/` | `dist/release/v1.0.1/manifest.json` |
| Embedded Python production desktop path | Sealed Tauri + WASM installers |
| FastAPI-first end-user flow | Offline WASM production runtime |

---

## Tests (certification gate includes)

| Suite | Included in gate |
|-------|------------------|
| Engine contract / manifest | ✓ ENGINE CONTRACT stage |
| Universal WASM runtime | ✓ RUNTIME stage |
| Installer seal (26D.1) | ✓ PACKAGING / INSTALLER SEAL |
| Offline seal (26D.2) | ✓ OFFLINE SEAL stage |
| WASM parity | Optional (skipped when wasmtime unavailable) |

```bash
poetry run python scripts/ci_release_gate.py --skip-build
poetry run pytest tests/release/test_phase26d2_offline_seal.py tests/runtime/test_phase26c_p0_universal_wasm.py -q
```

---

## Distribution (v1.0.1)

| Item | Status | Notes |
|------|--------|-------|
| **Windows Setup** | ☐ Build | `dist/windows/OraeAevara_Setup.exe` |
| **Windows Portable** | ☐ Build | `dist/windows/OraeAevara_Portable.zip` |
| **Linux AppImage** | ☐ Build | `dist/linux/OraeAevara-v1.0.1-x86_64.AppImage` |
| **Android APK/AAB** | ☐ Build | `dist/android/` |
| **iOS IPA** | ☐ Build | `dist/ios/` |
| **SHA256 checksums** | ☐ Verify | `dist/windows/SHA256SUMS.txt` |
| **Release certification** | ☐ Verify | `dist/release/release_certification.json` |
| **Human release report** | ☐ Verify | `dist/release/RELEASE_REPORT.md` |
| **Code signing** | ☐ Optional | See [ORAE_AEVARA_CODE_SIGNING.md](ORAE_AEVARA_CODE_SIGNING.md) |

### Version identity (must match everywhere)

| Field | Value |
|-------|-------|
| Product release | **1.0.1** |
| Engine contract | **v1** |
| WASM engine | **1.0.0** |
| Calendar artifact | **calendar_v1-1-1** |

---

## GitHub

| Item | Status | Notes |
|------|--------|-------|
| **Repository visibility** | ☐ Set public | After checklist complete |
| **Release tag** | ☐ Create | `v1.0.1` annotated tag |
| **GitHub Release** | ☐ Publish | Attach platform bundles + `RELEASE_REPORT.md` + certification JSON |
| **Release description** | ☐ Write | Summarize offline WASM runtime, platforms built, certification status |

Suggested topics: `astronomy`, `calendar`, `ephemeris`, `wasm`, `tauri`, `expo`, `offline-first`

---

## Pre-push command summary

```bash
# From repository root

# 1. Full release build (maintainer host)
poetry run python scripts/build_release_all.py

# 2. Offline seal + certification report
poetry run python scripts/verify_release_offline_seal.py --write-report --strict

# 3. Reproducibility
poetry run python scripts/verify_release_reproducibility.py

# 4. CI certification gate
poetry run python scripts/ci_release_gate.py --skip-build

# 5. Documentation sync audit
poetry run python scripts/verify_documentation_sync.py
```

---

## Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Maintainer | | | |
| Legal review (if applicable) | | | |

---

## Related documents

- [ARCHITECTURE_HISTORY.md](ARCHITECTURE_HISTORY.md)
- [ORAE_AEVARA_v1_0_1_RELEASE.md](ORAE_AEVARA_v1_0_1_RELEASE.md)
- [ORAE_AEVARA_BUILD_PIPELINE.md](ORAE_AEVARA_BUILD_PIPELINE.md)
- [README.md](../README.md)
