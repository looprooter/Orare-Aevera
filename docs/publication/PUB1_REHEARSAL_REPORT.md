# PUB-1 Unsigned Release Rehearsal Report

**Date:** 2026-07-13  
**Product:** Orae Aevara **1.0.1**  
**Publisher:** Alien-Archaean Compositor · **Author:** Owen Archaea  
**Host:** Windows (`win32`)

---

## Result

`PUB1_REHEARSAL_OK` — unsigned Release Candidate assembled with verified checksums.

**Candidate:** `dist/release/candidates/OraeAevara-1.0.1/`

### Layout

```text
OraeAevara-1.0.1/
  packages/
  checksums/SHA256SUMS
  signatures/README.md    # PUB-2 placeholder
  evidence/evidence_manifest.json
  release_candidate.json
  release_notes.md
```

### Science digests (unchanged across rehearsal)

| Authority | SHA-256 |
|-----------|---------|
| Runtime Bundle | `05af178437f055f2a3c3d74053810f27716946855795325882fef8791bd13064` |
| Calendar WASM | `0c2a176766235fe2b620d2defff4ff02f4beb7b11597b8f43c56c65f989eac81` |
| COSMOLOGY | `dfed3a24702fb26e6b9ba3b3f6affd6d4f497e359e6ea759ff63f59e5cc0d61b` |
| UAEC | `784c6b64f2f720ffd3607208d186d29b4c208ad5dec918d1682fea21c6328b3e` |

### Platforms validated on this host

| Platform | Status |
|----------|--------|
| Windows portable ZIP | Produced + checksummed (`e648d6319bb4378d…`) |
| Windows installer EXE | Produced + checksummed (`c6cf26cded6ebb65…`) |
| Linux AppImage / Flatpak | Skipped — no Linux ELF platform artifact on this host |
| macOS DMG | Skipped — no macOS application_bundle on this host |
| Android APK/AAB | Skipped — no registered application_package |
| iOS IPA | Skipped — no registered application_package |

**Snapshot:** `c8e3c3aab7b216d6a2647d9d3da43316ae69e133f59a901abc6ff9c990deedfd`

These skips are expected on a Windows-only rehearsal host. Architecture paths remain certified by Phase D/F tests with fixtures.

---

## PUB-2 readiness

- [ ] Finalize GPG identity (Alien-Archaean Compositor / Owen Archaea)
- [ ] Configure Git commit/tag signing
- [ ] Upload public key to GitHub
- [ ] Arm platform signing credentials (Authenticode, Apple, Android, iOS)
- [ ] Re-run release with production signatures
- [ ] Create GitHub Release for v1.0.1
- [ ] Native CI runners for Linux / macOS / mobile artifacts

---

## How to re-run

```bash
poetry run python scripts/build/rehearse_unsigned_release.py --force
```
