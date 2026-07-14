# Phase F — Multi-Platform Release Certification & Signing

| Field | Value |
|-------|-------|
| **Program** | Orae Aevara Platform Certification |
| **Phase** | Phase F — Production Release Certification |
| **Date** | 2026-07-13 |
| **Prerequisites** | Phase A–E · REL-3A–3F · Phase D |

---

## 0. Law

```text
BUILD_GRAPH produces.
Snapshotter records.
REL packages.
Signing certifies.
Distribution publishes.
```

No layer inversion. Credentials never enter BUILD_GRAPH or the repository.

---

## 1. Delivered layers

| Stream | Location |
|--------|----------|
| **F-A** Release Candidate | `scripts/releng/release_candidate/` · `assemble_release_candidate.py` |
| **F-B** Signing framework | `scripts/releng/signing/interface.py` |
| **F-C** Windows Authenticode | `scripts/releng/signing/windows.py` |
| **F-D** macOS codesign/notarize | `scripts/releng/signing/macos.py` |
| **F-E** Android keystore | `scripts/releng/signing/android.py` |
| **F-F** iOS codesign | `scripts/releng/signing/ios.py` |
| **F-G** Linux GPG trust | `scripts/releng/signing/linux.py` |
| **F-H** Evidence manifest | `candidates/<id>/evidence/evidence_manifest.json` |
| **F-I** CI matrix | `scripts/ci/release_matrix/` · `.github/workflows/release-matrix.yml` |
| **F-J** Certification tests | `tests/release/test_phase_f_certification.py` |

---

## 2. Release Candidate shape

```text
dist/release/candidates/OraeAevara-<version>/
  release_candidate.json
  packages/
  evidence/evidence_manifest.json
```

Binds:

- snapshot_id
- runtime_bundle_sha256
- calendar_sha256
- cosmology_sha256
- uaec_sha256
- per-platform package digests + optional signatures

---

## 3. Signing model

| Mode | Trigger | Trust tier |
|------|---------|------------|
| Unsigned development | default | `development` |
| Fixture detached sidecar | `ORAE_SIGN_FIXTURE=1` | `fixture` (CI/tests) |
| Production tooling | platform env credentials | `production` |

### Credential env refs (never committed)

| Platform | Keys |
|----------|------|
| Windows | `ORAE_WIN_SIGNTOOL`, `ORAE_WIN_CERT_PFX`, `ORAE_WIN_CERT_PASSWORD`, `ORAE_WIN_CERT_THUMBPRINT`, `ORAE_WIN_TIMESTAMP_URL` |
| macOS | `ORAE_MACOS_SIGN_IDENTITY`, `ORAE_MACOS_NOTARY_PROFILE` |
| Linux | `ORAE_LINUX_GPG_KEY_ID`, `ORAE_LINUX_GPG_KEY` |
| Android | `ORAE_ANDROID_KEYSTORE`, `ORAE_ANDROID_KEY_ALIAS`, `ORAE_ANDROID_KEYSTORE_PASSWORD`, `ORAE_ANDROID_KEY_PASSWORD` |
| iOS | `ORAE_IOS_SIGN_IDENTITY`, `ORAE_IOS_PROVISIONING_PROFILE`, `ORAE_IOS_ENTITLEMENTS` |

**PUB-2 Windows:** Publisher **Rootlooper**. Arm with `scripts/releng/signing/arm_windows_signing.ps1`, set `ORAE_WIN_CERT_PASSWORD` in-process, then `scripts/build/pub2_finalize_windows_release.py --release-scope windows-only`. Authenticode signs the installer `.exe` only; portable `.zip` is checksum-only.

**PUB-2.1 scopes:** Snapshot Artifact Gate may be narrowed via `release_scope` (`windows-only`, …, `all-platforms`). Science digests always verify; out-of-scope platform artifacts do not block the release. See `docs/publication/PUB21_RELEASE_SCOPE.md`.

---

## 4. Evidence chain

```text
package → signature → platform artifact → snapshot
  → Runtime Bundle → COSMOLOGY → Calendar
```

Fail-closed on:

- wrong snapshot binding
- package digest mismatch
- runtime mutation (via snapshot load)
- signature removal / tamper (require_signed)

---

## 5. CI matrix status

Workflow: `.github/workflows/release-matrix.yml`

| Runner | Purpose | Status |
|--------|---------|--------|
| windows-latest | PE + installer + Authenticode | Scaffolded |
| ubuntu-latest | ELF + AppImage/Flatpak + GPG | Scaffolded |
| macos-latest | .app + DMG + notarization | Scaffolded |
| ubuntu-latest | Android EAS → register → sign | Scaffolded |
| macos-latest | iOS EAS → register → sign | Scaffolded |
| aggregate | `assemble_release_candidate.py` | Scaffolded (needs packages) |

CI documents runners; production compile/sign steps arm when secrets exist.

---

## 6. Platforms certified (Phase F)

| Platform | Package | Signing layer | Evidence |
|----------|---------|---------------|----------|
| Windows | ZIP/Installer | Authenticode hooks + fixture | Yes |
| Linux | AppImage/Flatpak | GPG hooks + fixture | Yes |
| macOS | DMG | codesign/notarize hooks + fixture | Yes |
| Android | APK/AAB | apksigner hooks + fixture | Yes |
| iOS | IPA | codesign hooks + fixture | Yes |

“Certified” here means the **production trust architecture** is in place and fail-closed tested. Live store credentials and CI native compiles remain operational follow-through.

---

## 7. Explicit non-goals (remaining)

- Private keys in repository
- App Store / Play Store / Flathub upload automation
- Automatic store approval
- Marketing release automation
- Science / Runtime / Calendar / COSMOLOGY changes

---

## 8. Success condition

```text
release OraeAevara <version>
  → Release Candidate
  → optional sign
  → evidence_manifest.json
```

proves every platform package descends from one snapshot, one Runtime Bundle, one Calendar, one COSMOLOGY, with verifiable release provenance.
