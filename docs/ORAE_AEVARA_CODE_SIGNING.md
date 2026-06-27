# Orae Aevara — Code Signing Preparation (Phase 20.7)

**Status:** Documentation only — no certificates or signatures applied in v1.0.1.

---

## Purpose

Prepare for Authenticode signing of Orae Aevara Windows distributables in a future release, without requiring certificates during Phase 20.7.

---

## Files to sign (priority order)

| File | Role | Sign first? |
|------|------|-------------|
| `OraeAevara_Setup.exe` | Inno Setup installer | **Yes** — primary user trust surface |
| `OraeAevara.exe` | Product launcher | **Yes** — Start Menu / Desktop shortcut target |
| `runtime\python\python.exe` | Embedded interpreter | Optional — large; rarely launched directly |

**Do not sign** individual Python `.pyd` / `.dll` files unless a security policy requires it.

---

## Recommended certificate type

| Option | Use case |
|--------|----------|
| **Standard Code Signing** | Individual / open-source projects |
| **EV Code Signing** | Immediate SmartScreen reputation (recommended for public beta) |
| **Organization Validation (OV)** | Orae Aevara Project as publisher name |

Publisher display name should match installer metadata: **Orae Aevara Project**.

---

## Recommended Windows workflow

### 1. Obtain certificate

Purchase from a trusted CA (DigiCert, Sectigo, SSL.com, etc.) or use an internal enterprise CA for private distribution.

Store in:

- Hardware token (EV — recommended), or
- Windows certificate store (exportable PFX for CI with HSM-backed secret)

### 2. Sign the launcher

```powershell
signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 `
  /f "C:\certs\orae_aevara.pfx" /p "***" `
  "dist\OraeAevara_staging\OraeAevara.exe"
```

### 3. Sign the installer (after Inno compile)

```powershell
signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 `
  /f "C:\certs\orae_aevara.pfx" /p "***" `
  "dist\OraeAevara_v1.0.1\OraeAevara_Setup.exe"
```

### 4. Verify signatures

```powershell
signtool verify /pa /v "dist\OraeAevara_v1.0.1\OraeAevara_Setup.exe"
Get-AuthenticodeSignature "dist\OraeAevara_v1.0.1\OraeAevara_Setup.exe"
```

---

## Timestamp server support

Always timestamp signatures so binaries remain valid after certificate expiry.

| Provider | RFC 3161 URL |
|----------|----------------|
| DigiCert | `http://timestamp.digicert.com` |
| Sectigo | `http://timestamp.sectigo.com` |
| GlobalSign | `http://timestamp.globalsign.com/tsa/r6advanced1` |

Use `/tr` (RFC 3161) with `/td SHA256` in modern `signtool`.

---

## Integration into release pipeline

Add an optional post-build step to `scripts/build_orae_aevara_release.py`:

```text
build staging → build OraeAevara.exe → sign OraeAevara.exe
              → compile Inno installer → sign OraeAevara_Setup.exe
              → regenerate SHA256SUMS.txt
```

Environment variables (suggested):

| Variable | Purpose |
|----------|---------|
| `ORAE_SIGN_PFX` | Path to `.pfx` file |
| `ORAE_SIGN_PASSWORD` | PFX password (CI secret) |
| `ORAE_TIMESTAMP_URL` | Timestamp server URL |

**Never commit certificates or passwords to the repository.**

---

## SmartScreen expectations

Unsigned v1.0.1 builds may show:

> Windows protected your PC — Microsoft Defender SmartScreen prevented an unrecognized app from starting.

Signing with an **EV** certificate establishes reputation fastest. Standard certificates build reputation over download volume.

Document this in release notes (done in v1.0.1).

---

## Portable ZIP signing

ZIP archives are not Authenticode-signed. Users extract `OraeAevara.exe` from the archive — signing the **launcher inside the ZIP before zipping** is the correct approach:

1. Sign `dist/OraeAevara_staging/OraeAevara.exe`
2. Build `OraeAevara_Portable.zip` from signed staging
3. Publish `SHA256SUMS.txt` for integrity verification

---

## Checklist before first signed release

- [ ] Publisher name matches `Orae Aevara Project` in installer and PE metadata
- [ ] `OraeAevara.exe` signed with SHA-256 + timestamp
- [ ] `OraeAevara_Setup.exe` signed with SHA-256 + timestamp
- [ ] `signtool verify` passes on clean Windows VM
- [ ] SmartScreen tested on VM without prior reputation
- [ ] Updated `SHA256SUMS.txt` published alongside signed artifacts
