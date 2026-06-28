# Orae Aevara v1.0.1 — Installer Verification Report

**Date:** 2026-06-01  
**Phase:** 20.7  
**Build machine:** Windows 10 x64 (developer workstation)

---

## Summary

| Distribution | Automated verification | Manual verification |
|--------------|------------------------|---------------------|
| **Portable ZIP** | **PASS** | Recommended on clean VM |
| **Windows installer** | Script ready; `ISCC.exe` not on build machine | Required before public release |

---

## Portable release — verified

**Command:**

```bash
poetry run python scripts/verify_portable_release.py
```

**Result:** `EMBEDDED_RUNTIME_OK`

| Check | Result |
|-------|--------|
| ZIP extracts cleanly | ✓ |
| `OraeAevara.exe` present at archive root | ✓ |
| Embedded layout `validate` | ✓ Pass |
| `GET /health` | ✓ 200 |
| `GET /observatory` | ✓ 200 (static HTML) |
| `GET /calendar` | ✓ 200 (static HTML) |
| `GET /calendar/now` | ✓ 200 (artifact payload) |
| `GET /cosmology/live` | ✓ 200 |
| Poetry required | ✗ Not used |
| Node / Expo / Metro | ✗ Not used |

**Executable metadata verified:**

| Property | Value |
|----------|-------|
| ProductName | Orae Aevara |
| CompanyName | Orae Aevara Project |
| ProductVersion | 1.0.1.0 |
| LegalCopyright | Copyright (C) 2026 Orae Aevara Project |

---

## Windows installer — build status

**Inno Setup script:** `packaging/windows/OraeAevara.iss`

| Installer feature | Implemented |
|-------------------|-------------|
| Program Files install | ✓ `{autopf}\Orae Aevara` |
| Runtime layout preserved | ✓ Full staging tree |
| Embedded Python + artifact + frontend | ✓ Bundled |
| Start Menu shortcut | ✓ |
| Optional Desktop shortcut | ✓ (checked by default) |
| Uninstaller | ✓ Inno standard |
| Custom finish message | ✓ |
| Launch + Release Notes checkboxes | ✓ `[Run]` section |
| No network download | ✓ |
| No telemetry / bundled software | ✓ |

**Build blocker on this machine:** Inno Setup 6 (`ISCC.exe`) is not installed.

**To produce `OraeAevara_Setup.exe`:**

1. Install [Inno Setup 6](https://jrsoftware.org/isinfo.php)
2. Run:

```bash
poetry run python scripts/build_orae_aevara_release.py
```

Or compile directly:

```bat
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" packaging\windows\OraeAevara.iss
```

---

## Installer — manual verification checklist (clean VM)

Perform on a Windows VM **without** Poetry, Node, or Python preinstalled:

| Step | Expected |
|------|----------|
| 1. Run `OraeAevara_Setup.exe` | Installer wizard opens with Orae Aevara branding |
| 2. Select install location | Defaults to `C:\Program Files\Orae Aevara` |
| 3. Complete install | Message: *Orae Aevara v1.0.1 has been successfully installed.* |
| 4. Check Start Menu | **Orae Aevara** shortcut present |
| 5. Check Desktop | Shortcut present if task was selected |
| 6. Launch from Start Menu | Browser opens Observatory at `http://127.0.0.1:8000/observatory` |
| 7. Open Calendar tab | Calendar loads from artifact |
| 8. Check Task Manager | `python.exe` under install dir (embedded runtime) — no `poetry`, `node`, `expo` |
| 9. Run Uninstaller | Application removed from Program Files and Start Menu |
| 10. Verify `logs/` and `user/` cleaned | Removed by uninstall rules |

---

## Release bundle — verified

**Path:** `dist/OraeAevara_v1.0.1/`

| Artifact | Present |
|----------|---------|
| `OraeAevara_Portable.zip` | ✓ |
| `RELEASE_NOTES.md` | ✓ |
| `LICENSE.txt` | ✓ |
| `SHA256SUMS.txt` | ✓ |
| `OraeAevara_Setup.exe` | Pending Inno Setup on build machine |

---

## Remaining manual steps before public release

1. Install Inno Setup 6 and build `OraeAevara_Setup.exe`
2. Run installer checklist on a clean Windows VM
3. (Recommended) Authenticode-sign `OraeAevara.exe` and `OraeAevara_Setup.exe` — see [`ORAE_AEVARA_CODE_SIGNING.md`](ORAE_AEVARA_CODE_SIGNING.md)
4. Re-generate `SHA256SUMS.txt` after signing

---

## Runtime behavior

**No changes** to Calendar, Cosmology, API, UI, artifact, or certification vs Phase 20.6.
