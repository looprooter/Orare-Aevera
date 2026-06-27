# Orae Aevara v1.0.1 — Release Notes

**Release date:** June 2026  
**Platform:** Windows (x64)  
**Certified artifact:** `calendar_v1-1-1` (artifact mode)

---

## Orae Aevara v1.0.1

The first production-quality desktop release of **Orae Aevara** — a deterministic
Aevaran Observatory and Calendar application.

---

## Highlights

- **Embedded runtime** — self-contained Python + FastAPI; no Poetry, pip, or virtualenv required
- **Certified calendar artifact** — frozen `calendar_v1-1-1` bundle (444 dynamic month panels)
- **Static frontend** — production web UI served by the local API (no Expo, Metro, or Node at runtime)
- **Embedded cosmology engine** — live Observatory pipeline with ELP lunar ephemeris data
- **No developer toolchain required** — double-click to launch after install or portable extract

---

## What is included

| Component | Description |
|-----------|-------------|
| OraeAevara_Setup.exe | Windows installer (Program Files, Start Menu, optional Desktop shortcut) |
| OraeAevara_Portable.zip | Extract-and-run portable distribution |
| Embedded Python 3.10 | Locked API dependencies pre-installed |
| Static UI | Observatory (default) and Calendar tabs |
| Calendar artifact | `calendar_v1-1-1` with registry pointer |
| Uninstaller | Removes application via Windows Add/Remove Programs |

---

## System requirements

- Windows 10 or later (64-bit)
- ~200 MB disk space (installed)
- Local loopback network (127.0.0.1:8000) — no internet required for normal use

---

## Quick start

### Installed version

1. Run `OraeAevara_Setup.exe`
2. Complete the installer (optional Desktop shortcut)
3. Launch **Orae Aevara** from the Start Menu
4. Observatory opens in your system browser

### Portable version

1. Extract `OraeAevara_Portable.zip` to any folder
2. Double-click `OraeAevara.exe`
3. Observatory opens in your system browser

---

## Known limitations

- **Windows-first release** — installer and portable build target Windows x64 only
- **Android packaging** — planned for a future phase
- **Linux / macOS packaging** — planned for a future phase
- **Code signing** — executables are not Authenticode-signed in v1.0.1 (see signing documentation)
- **SmartScreen** — unsigned builds may show a Windows SmartScreen prompt on first run

---

## Unchanged from certification baseline

Calendar logic, cosmology engine, API contracts, UI behavior, and artifact
certification architecture are unchanged from the Phase 20.5/20.6 runtime baseline.
This release changes **distribution only**.

---

## Support

See `README_FIRST_RUN.md` in the installation directory for troubleshooting.
