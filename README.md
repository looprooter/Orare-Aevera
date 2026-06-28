# Orae Aevara

**Release:** v1.0.1 · **Platform:** Windows x64 (portable + installer) · **Status:** First public release candidate

> **Publication notice.** Orae Aevara is published under a **source-available, all-rights-reserved** model. The repository is public to provide transparency into the implementation. You may access and inspect the source through ordinary repository hosting (including the temporary copies that entails). Modification, redistribution, derivative works, and commercial use are **not** currently authorized without explicit written permission. See [LICENSE](LICENSE).

---

## What Orae Aevara is

**Orae Aevara** is a deterministic **Aevaran Observatory and Calendar** platform. Given a single continuous atomic time coordinate (seconds since the Mayan epoch), the system computes a coherent astronomical state — solar and lunar positions, Earth orientation, planetary ephemerides — and derives a certified calendar presentation from that physics layer.

The product is **not** a generic calendar app or a fitted ephemeris lookup table. It is a **time-to-cosmos mapping engine** with a frozen, certified calendar artifact for end-user performance.

| Layer | Package | Role |
|-------|---------|------|
| **Cosmology** | `COSMOLOGY/` | Physical state engine (VSOP87B, ELP lunar theory, IAU precession/nutation) |
| **Calendar** | `CALENDAR/` | Structure compiler: events → cycles → panels → certified artifact |
| **Data** | `DATA/` | Reference ephemeris coefficients, Horizons validation vectors |
| **API** | `api/` | FastAPI server — cosmology live routes, calendar artifact routes, static UI host |
| **UI** | `AstroApp/` → `frontend/dist/` | Expo/React source; production builds export static web UI |
| **Divination** | `DIVINATION/` | Future symbolic layer (skeleton; not on v1.0.1 runtime path) |

Scientific focus: **reproducible astronomical computation** from first principles, with explicit separation between physics (COSMOLOGY), calendar policy (CALENDAR), and presentation (AstroApp). Observatory cross-checks compare engine output against frozen NASA/JPL Horizons exports without modifying engine math.

---

## Repository philosophy

This repository is **public for transparency**, not as an open-source grant of rights.

| Goal | Status |
|------|--------|
| Public source code | ✓ This repository |
| Public documentation | ✓ `docs/` |
| Public binaries | ✓ GitHub Releases (Windows portable + installer) |
| Full implementation transparency | ✓ Certified artifact, engine, and UI source inspectable |

Orae Aevara is **not** released under an OSI-approved open-source license at this stage. Future relicensing remains possible. Third-party libraries embedded in release builds retain their own licenses — see [docs/ORAE_AEVARA_THIRD_PARTY_LICENSES.md](docs/ORAE_AEVARA_THIRD_PARTY_LICENSES.md).

---

## Platform support

| Platform | v1.0.1 | Notes |
|----------|--------|-------|
| **Windows x64** | ✓ Supported | Portable ZIP + Inno Setup installer; embedded CPython runtime |
| **macOS / Linux (dev)** | Partial | Source runs via Poetry; launcher scripts provided; no packaged release |
| **Android** | Planned | Expo source present; APK packaging deferred |

**System requirements (Windows release):** Windows 10+ (64-bit), ~200 MB disk, local loopback (`127.0.0.1:8000`). No internet required for normal use.

---

## Architecture overview

```
atomic time t (Mayan epoch)
    → COSMOLOGY.compute_state(t)  → CosmicState
    → CALENDAR (artifact mode)      → certified month panels (calendar_v1-1-1)
    → AstroApp (static export)      → Observatory + Calendar tabs
```

**Certified runtime path (v1.0.1):** The launcher sets `ORACLE_CALENDAR_MODE=artifact`. The UI reads pre-compiled calendar panels from `CALENDAR/models/artifacts/calendar_v1-1-1/` (444 dynamic month panels). Live cosmology computation powers the Observatory tab via `/cosmology/live`.

**Top-level layout:**

```
OraeAevara/                    ← repository root on disk
├── COSMOLOGY/                 The Aevaran Engine — physical state
├── CALENDAR/                  Calendar compiler + certified artifact
├── DIVINATION/                Meaning layers (future)
├── DATA/                      ELP coefficients, Horizons snapshots
├── AstroApp/                  UI source (Expo / React Native)
├── api/                       HTTP API + static UI mount
├── frontend/dist/             Production static web export
├── packaging/                 Release manifest, build wrappers, installer
├── scripts/                   Launcher, builders, verification
├── tests/                     Regression + certification tests
├── docs/                      Architecture, phase reports, publication docs
└── legacy/                    Archived phase docs, historical artifacts
```

For the current directory map after Phase 21.2 stabilization, see [docs/ORAE_AEVARA_REPOSITORY_STRUCTURE.md](docs/ORAE_AEVARA_REPOSITORY_STRUCTURE.md).

---

## Quick start — end users (Windows release)

Download **OraeAevara_Portable.zip** or **OraeAevara_Setup.exe** from [GitHub Releases](https://github.com/PLACEHOLDER/orae-aevara/releases) *(update URL when published)*.

1. **Portable:** Extract the ZIP and double-click `OraeAevara.exe`
2. **Installed:** Run the installer, then launch from the Start Menu
3. Your browser opens the **Observatory** at `http://127.0.0.1:8000/observatory`
4. Switch to the **Calendar** tab at `/calendar`

No Poetry, pip, Node.js, or Expo is required for the release build.

See [README_FIRST_RUN.md](README_FIRST_RUN.md) for troubleshooting and [docs/ORAE_AEVARA_v1_0_1_RELEASE.md](docs/ORAE_AEVARA_v1_0_1_RELEASE.md) for release notes.

---

## Quick start — developers (from source)

**Prerequisites:** Python 3.10+, Poetry 1.2+. Node.js 18+ only if rebuilding the UI.

```bash
git clone https://github.com/PLACEHOLDER/orae-aevara.git
cd OraeAevara

poetry install --with api
poetry run python scripts/orae_aevara_launcher.py validate

# Windows
start_orae_aevara.bat

# macOS / Linux
./start_orae_aevara.sh
```

**Run tests:**

```bash
poetry run pytest tests -q
```

**Rebuild static UI** (after editing `AstroApp/`):

```bash
cd AstroApp && npm install && cd ..
poetry run python scripts/build_static_frontend.py
```

Build wrappers are under `packaging/build/`. See [docs/ORAE_AEVARA_BUILD_PIPELINE.md](docs/ORAE_AEVARA_BUILD_PIPELINE.md).

---

## Build a Windows release (maintainers)

From a Windows build host with Poetry, Node.js, .NET Framework (`csc.exe`), and optionally Inno Setup 6:

```bat
packaging\build\build_embedded_python.bat
packaging\build\build_static_frontend.bat
packaging\build\build_orae_aevara_package.bat
packaging\build\build_orae_aevara_release.bat
```

Output: `dist/OraeAevara_v1.0.1/` — portable ZIP, SHA256 checksums, release notes, and installer (when ISCC is available).

See [docs/ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md](docs/ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md).

---

## Licensing

| Document | Purpose |
|----------|---------|
| [LICENSE](LICENSE) | Orae Aevara source-available, all-rights-reserved terms |
| [docs/ORAE_AEVARA_THIRD_PARTY_LICENSES.md](docs/ORAE_AEVARA_THIRD_PARTY_LICENSES.md) | Attribution for embedded CPython, Python packages, Expo/React, and reference data |

**Summary:** Copyright © 2026 Orae Aevara Project. All rights reserved. Source is published for inspection via repository hosting only. No other permission is granted to copy, reproduce, modify, distribute, sublicense, commercialize, create derivative works from, or otherwise exploit this software without explicit written permission.

---

## Naming conventions

| Form | Usage |
|------|-------|
| **Orae Aevara** | Product name, user-facing strings, installer, documentation titles |
| **OraeAevara** | File and executable names (`OraeAevara.exe`, `OraeAevara_Portable.zip`), GitHub repo slug candidate |
| **Orae_Aevara** | Documentation filenames (`ORAE_AEVARA_*.md`), internal phase identifiers |
| **OraeAevara** (folder) | Repository root on disk (renamed from historical `Oracle_LLM/`) |
| **oracle-llm** | Poetry package name in `pyproject.toml` (historical; not renamed in v1.0.1) |
| **Aevara / Aevaran** | Architectural lineage terms (engine, calendar, epoch) |

Folder renames are deferred to a future phase. See [docs/ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md](docs/ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md) § Naming.

---

## Documentation index

| Topic | Document |
|-------|----------|
| Repository layout | [ORAE_AEVARA_REPOSITORY_STRUCTURE.md](docs/ORAE_AEVARA_REPOSITORY_STRUCTURE.md) |
| Runtime dependencies | [ORAE_AEVARA_RUNTIME_DEPENDENCIES.md](docs/ORAE_AEVARA_RUNTIME_DEPENDENCIES.md) |
| Packaging inventory | [ORAE_AEVARA_PACKAGING_INVENTORY.md](docs/ORAE_AEVARA_PACKAGING_INVENTORY.md) |
| Build pipeline | [ORAE_AEVARA_BUILD_PIPELINE.md](docs/ORAE_AEVARA_BUILD_PIPELINE.md) |
| Embedded runtime | [ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md](docs/ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md) |
| Static frontend | [ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md](docs/ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md) |
| Release notes v1.0.1 | [ORAE_AEVARA_v1_0_1_RELEASE.md](docs/ORAE_AEVARA_v1_0_1_RELEASE.md) |
| Public release checklist | [ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md](docs/ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md) |
| Phase 21.3 (publication) | [ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md](docs/ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md) |
| Cosmology engine | [COSMOLOGY/README.md](COSMOLOGY/README.md) |
| Calendar compiler | [CALENDAR/README.md](CALENDAR/README.md) |
| UI source | [AstroApp/README.md](AstroApp/README.md) |

---

## Website

A dedicated project website is **planned** (domain TBD). GitHub Pages or Cloudflare Pages may host documentation mirrors in a future phase. Release binaries are distributed via **GitHub Releases** for v1.0.1.

---

## Version

**Product version:** v1.0.1 · **Certified artifact:** `calendar_v1-1-1` · **Manifest:** [packaging/runtime_manifest.json](packaging/runtime_manifest.json)
