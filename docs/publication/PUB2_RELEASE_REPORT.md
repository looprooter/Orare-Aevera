# PUB-2 — Final Release Integration Report

**Date:** 2026-07-14  
**Release:** Orae Aevara 1.0.1  
**Publisher:** Rootlooper  
**Author:** Owen Archaea  
**Status:** PREPARED LOCALLY — not published (no push / no tags / no GitHub Release)

---

## Identity status

| Field | Value |
|-------|--------|
| Publisher (was) | Alien-Archaean Compositor |
| Publisher (now) | **Rootlooper** |
| Author | Owen Archaea (unchanged) |
| Package / product names | Orae Aevara (unchanged) |

Publication surfaces updated: README, LICENSE, SECURITY, CHANGELOG, pyproject, GitHub templates, REL release notes / Inno `AppPublisher`, rehearsal constants.

---

## Signing status

| Item | Status |
|------|--------|
| Certificate location | `C:\Users\Omar\Code\Secrets\Rootlooper-CodeSigning.pfx` (outside repo) |
| Env interface | `ORAE_WIN_CERT_PFX` · `ORAE_WIN_CERT_PASSWORD` · `ORAE_WIN_SIGNTOOL` · `ORAE_WIN_TIMESTAMP_URL` |
| Arm helper | `scripts/releng/signing/arm_windows_signing.ps1` |
| REL provider | `WindowsAuthenticodeProvider` (`scripts/releng/signing/windows.py`) |
| Authenticode | Real `signtool sign /fd SHA256` — PE/EXE only |
| Portable ZIP | Checksum-only (no Authenticode on ZIP) |
| Secrets in git | **Blocked** — `*.pfx` / keystores / `.env` in `.gitignore` |
| Password in environment | **Required before finalize** — not set in agent session |
| Release scope (PUB-2.1) | `--release-scope windows-only` (default) — Android/iOS/Linux/macOS drift does not block |

Fail closed when:

- PFX set without password
- `signtool` fails
- `require_signed` and PE remains unsigned
- Authenticode verify fails

---

## Artifact status

Expected after `pub2_finalize_windows_release.py` succeeds:

```text
dist/packages/windows/
  OraeAevara-1.0.1-windows-installer.exe   # Authenticode
  OraeAevara-1.0.1-windows-portable.zip    # SHA-256 only

dist/release/candidates/OraeAevara-1.0.1/
  release_candidate.json
  release_notes.md
  packages/
  checksums/SHA256SUMS
  signatures/README.md
  evidence/evidence_manifest.json

dist/github_release/OraeAevara-1.0.1/
  uploads/           # convenience copies for GitHub Release upload
  release_candidate/
  RELEASE_NOTES.md
  SHA256SUMS
  bundle_manifest.json
```

**Current blocker for Authenticode:** `ORAE_WIN_CERT_PASSWORD` is **unset** in the agent session.

Existing local inputs (ready):

| Asset | Location |
|-------|----------|
| Snapshot (PUB-1.5) | `dist/release/snapshots/3c1b2dbcce93bc08104bcf813c507caf437a5ca14f6033eab000675e2812cd23/` |
| Installer (unsigned until finalize) | `dist/packages/windows/OraeAevara-1.0.1-windows-installer.exe` |
| Portable ZIP | `dist/packages/windows/OraeAevara-1.0.1-windows-portable.zip` |
| PFX | `C:\Users\Omar\Code\Secrets\Rootlooper-CodeSigning.pfx` |

---

## Verification results (so far)

| Check | Result |
|-------|--------|
| Publisher string → Rootlooper | PASS (source) |
| Phase F unit tests | PASS (9/9 after Authenticode ZIP skip ordering fix) |
| Science digests locked in finalize script | Yes (PUB-1.5 digests) |
| Authenticode sign+verify | PENDING (password + package build) |
| RC checksum verify | PENDING |
| GitHub bundle prep | PENDING finalize run |

Locked science digests (must remain identical):

| Artifact | SHA-256 |
|----------|---------|
| Runtime Bundle | `05af178437f055f2a3c3d74053810f27716946855795325882fef8791bd13064` |
| Calendar | `0c2a176766235fe2b620d2defff4ff02f4beb7b11597b8f43c56c65f989eac81` |
| COSMOLOGY | `dfed3a24702fb26e6b9ba3b3f6affd6d4f497e359e6ea759ff63f59e5cc0d61b` |
| UAEC | `784c6b64f2f720ffd3607208d186d29b4c208ad5dec918d1682fea21c6328b3e` |

---

## How to finish signing locally

```powershell
cd C:\Users\Omar\Code\OraeAevara
. .\scripts\releng\signing\arm_windows_signing.ps1
$env:ORAE_WIN_CERT_PASSWORD = '<pfx-password>'   # process env only — never commit

# Snapshot id from last certified Snapshotter run, e.g. PUB-1.5:
poetry run python scripts/build/pub2_finalize_windows_release.py `
  --snapshot-id <SNAPSHOT_ID> `
  --force
```

Then re-check:

```powershell
& $env:ORAE_WIN_SIGNTOOL verify /pa dist\packages\windows\OraeAevara-1.0.1-windows-installer.exe
Get-Content dist\release\candidates\OraeAevara-1.0.1\checksums\SHA256SUMS
```

---

## Remaining manual steps before publication

1. Set `ORAE_WIN_CERT_PASSWORD` and run `pub2_finalize_windows_release.py`
2. Confirm Authenticode verify + science digests unchanged
3. Review `docs/publication/PUB2_RELEASE_REPORT.md` artifact section fill-in
4. `git remote add origin …` (when ready)
5. Commit remaining PUB-2 source (not secrets)
6. `git tag v1.0.1` (only when you choose to publish)
7. `git push` + create GitHub Release
8. Upload `dist/github_release/OraeAevara-1.0.1/uploads/*` + `SHA256SUMS`

**Do not** push, tag, or create the GitHub Release from this PUB-2 prep session unless you explicitly decide to publish.

---

## Files created

- `scripts/releng/common/identity.py`
- `scripts/releng/signing/arm_windows_signing.ps1`
- `scripts/build/pub2_finalize_windows_release.py`
- `docs/publication/PUB2_RELEASE_REPORT.md` (this file)

## Files modified (summary)

- `.gitignore` — ignore PFX/keystores/env/`__pycache__`/logs
- `scripts/releng/signing/windows.py` — PFX+password arming; skip Authenticode for ZIP; post-sign digest evidence
- `scripts/releng/release_candidate/assemble.py` — Rootlooper notes; re-hash after sign; copy signed PE back to package tree
- `scripts/releng/windows/installer.py` — Inno `AppPublisher=Rootlooper`
- README / LICENSE / LICENSE.txt / SECURITY / CHANGELOG / pyproject / docs/publication/* / GitHub templates / rehearse constants / `tauri/src-tauri/Cargo.toml` authors
