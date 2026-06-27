# Orae Aevara — Phase 20.7 Distribution & Release

**Version:** 1.0.1  
**Status:** Complete (portable verified; installer requires Inno Setup on build machine)  
**Scope:** Distribution only — no runtime, API, UI, or certification changes.

---

## Objective

Deliver the first production-quality Windows desktop release pipeline:

- Windows installer (Inno Setup)
- Portable ZIP distribution
- Release bundle with checksums and legal artifacts
- Product branding and executable metadata

---

## Release bundle

**Output:** `dist/OraeAevara_v1.0.1/`

```
OraeAevara_v1.0.1/
├── OraeAevara_Setup.exe      ← Windows installer (when Inno Setup 6 is installed)
├── OraeAevara_Portable.zip   ← extract-and-run portable build
├── RELEASE_NOTES.md
├── LICENSE.txt
└── SHA256SUMS.txt
```

### Build command

```bash
poetry run python scripts/build_orae_aevara_release.py
```

Or: `packaging/build/build_orae_aevara_release.bat`

**Prerequisites (build machine only):**

| Tool | Purpose |
|------|---------|
| Poetry + embedded Python (Phase 20.6) | Runtime package |
| Static frontend export (Phase 20.5) | `frontend/dist/` |
| Pillow (poetry venv) | `OraeAevara.ico` generation |
| .NET Framework `csc.exe` | `OraeAevara.exe` with metadata |
| Inno Setup 6 (`ISCC.exe`) | `OraeAevara_Setup.exe` |

---

## Installer architecture (Inno Setup)

**Script:** `packaging/windows/OraeAevara.iss`

| Feature | Implementation |
|---------|----------------|
| Install location | `{autopf}\Orae Aevara` (Program Files), user-selectable |
| Payload | Full `dist/OraeAevara_staging/` tree |
| Start Menu | `Orae Aevara` → `OraeAevara.exe` |
| Desktop shortcut | Optional task (checked by default) |
| Uninstaller | Standard Inno uninstall + removes `logs/` and `user/` |
| Branding | `OraeAevara.ico` (JWST-inspired icon) |
| Version | 1.0.1 |
| Finish message | *Orae Aevara v1.0.1 has been successfully installed.* |
| Post-install options | ☐ Launch Orae Aevara now · ☐ Open Release Notes |
| Network | **None** — all files bundled |

**No telemetry. No bundled third-party software.**

### Compile installer only

```bat
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" packaging\windows\OraeAevara.iss
```

---

## Portable release architecture

1. `build_orae_aevara_release.py` stages runtime to `dist/OraeAevara_staging/`
2. Adds `OraeAevara.exe` (product launcher with metadata + icon)
3. Zips staging root → `OraeAevara_Portable.zip`

**User flow:**

```
Extract OraeAevara_Portable.zip
        ↓
Double-click OraeAevara.exe
        ↓
Embedded Python → FastAPI → Browser → Observatory
```

**Verify:**

```bash
poetry run python scripts/verify_portable_release.py
```

---

## Executable metadata (`OraeAevara.exe`)

Built via `scripts/build_orae_aevara_exe.py` (C# + `csc.exe`):

| Property | Value |
|----------|-------|
| Product Name | Orae Aevara |
| Company | Orae Aevara Project |
| Description | Orae Aevara (assembly); installer uses full description string |
| Version | 1.0.1.0 |
| Copyright | Copyright (C) 2026 Orae Aevara Project |
| Icon | `packaging/windows/OraeAevara.ico` (from JWST `icon.png`) |

Launcher invokes:

```
runtime\python\python.exe launcher\orae_aevara_launcher.py start
```

**No runtime behavior changes** vs `OraeAevara.bat`.

---

## Update process (future releases)

1. Bump `PRODUCT_VERSION` in `scripts/runtime_layout.py` and release scripts
2. Rebuild static frontend if UI changed
3. Rebuild embedded Python if API deps changed
4. Run `build_orae_aevara_release.py`
5. Verify portable + installer on clean VM
6. Publish `OraeAevara_vX.Y.Z/` bundle with new `SHA256SUMS.txt`
7. (Future) Sign `OraeAevara.exe` and `OraeAevara_Setup.exe` before publication

---

## Signing readiness

See [`ORAE_AEVARA_CODE_SIGNING.md`](ORAE_AEVARA_CODE_SIGNING.md).

v1.0.1 ships **unsigned**. Signing workflow is documented but not applied.

---

## Future release workflow

```
Tag release → build_orae_aevara_release.py → verify portable
           → compile Inno installer → smoke test on clean VM
           → (optional) Authenticode sign → publish bundle + SHA256SUMS
```

---

## Related files

| Path | Purpose |
|------|---------|
| `scripts/build_orae_aevara_release.py` | Master release builder |
| `packaging/windows/OraeAevara.iss` | Inno Setup script |
| `packaging/windows/OraeAevaraLauncher.cs` | Product launcher source |
| `scripts/build_orae_aevara_exe.py` | Compile launcher with metadata |
| `scripts/build_app_icon_ico.py` | PNG → ICO |
| `scripts/verify_portable_release.py` | Portable ZIP verification |
| `docs/ORAE_AEVARA_v1_0_1_RELEASE.md` | User-facing release notes |
| `docs/ORAE_AEVARA_PHASE20_7_INSTALLER_VERIFICATION.md` | Verification report |
