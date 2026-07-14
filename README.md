# Orae Aevara

**Product release:** v1.0.1 · **Engine contract:** v1 · **WASM engine:** 1.0.0 · **Calendar artifact:** `calendar_v1-1-1`

**Publisher:** Alien-Archaean Compositor · **Author:** Owen Archaea

> **Publication notice.** Orae Aevara is **source-available, all-rights-reserved**. The repository is public for transparency and independent verification. Modification, redistribution, derivative works, and commercial use are **not** authorized without explicit written permission. See [LICENSE](LICENSE).
>
> This is **not** an open contribution project. Do not open drive-by pull requests seeking merge of community patches; licensing and maintenance are governed by the License and this README.

---

## What it is

**Orae Aevara** is a deterministic **Aevaran Observatory and Calendar** — an offline-first application on a **universal WASM production runtime** and **Engine Contract v1**.

Given a continuous atomic time coordinate (seconds since the Mayan epoch), it computes a coherent astronomical state and derives a certified calendar presentation from that physics layer.

| Property | Description |
|----------|-------------|
| **Deterministic** | Same input → same output; golden-replay WASM in production |
| **Offline-first** | End-user packages need no network, local server, or toolchain |
| **Engine Contract v1** | Frozen `{ "op", "params" }` JSON API |
| **Multi-platform** | Windows, Linux, macOS, Android, iOS adapters around one Runtime Bundle |
| **Verifiable releases** | Snapshot → packages → checksums → (PUB-2) signatures |

It is **not** a generic calendar app or an ephemeris lookup table. It is a **time-to-cosmos mapping engine** with a certified calendar artifact.

| Layer | Role |
|-------|------|
| **COSMOLOGY** | Physical state (VSOP87B, ELP, IAU Earth orientation) |
| **CALENDAR** | Structure compiler → certified artifact |
| **Runtime Bundle** | Singular production runtime identity |
| **AstroApp** | UI (static desktop export + native mobile shells) |
| **BUILD_GRAPH** | Produces certified science + platform adapters |
| **REL** | Packages adapters; never rebuilds science |

---

## Architecture (short)

```text
BUILD_GRAPH  →  certified artifacts + Runtime Bundle
      ↓
Snapshotter  →  Release Snapshot (digest binding)
      ↓
REL          →  platform packages
      ↓
Release Candidate → checksums + evidence (+ signatures in PUB-2)
```

Production apps host the **Runtime Bundle**. Platforms differ only by native shell.

Publication overview: [docs/publication/PROJECT_ARCHITECTURE.md](docs/publication/PROJECT_ARCHITECTURE.md)

---

## Platform support (v1.0.1)

| Platform | Distribution | Notes |
|----------|--------------|-------|
| **Windows x64** | Portable ZIP + installer | Production path |
| **Linux x64** | AppImage + Flatpak | Native Linux host for certified ELF |
| **macOS** | DMG (`.app` bundle) | Native macOS host for certified bundle |
| **Android** | APK / AAB | Expo/EAS host → BUILD_GRAPH register → REL |
| **iOS** | IPA | Expo/EAS or Xcode → register → REL |

**End users** need only the installed package — no Python, Node, or Rust.

---

## Quick start — end users

1. Download the Version 1.0.1 Release Candidate / GitHub Release assets *(when published)*.
2. **Verify** checksums (and signatures after PUB-2): [VERIFYING_ORAE_RELEASES.md](docs/publication/VERIFYING_ORAE_RELEASES.md).
3. Install or extract; launch **Orae Aevara**.

> Do not trust this release. Verify it.

First-run help: [docs/development/README_FIRST_RUN.md](docs/development/README_FIRST_RUN.md)

---

## Quick start — developers / inspection

**Prerequisites:** Python 3.10+, [Poetry](https://python-poetry.org/), Node.js 18+ for UI rebuilds, Rust for Tauri when building desktop shells.

```bash
git clone <repository-url>
cd OraeAevara
poetry install --with api
poetry run pytest tests -q
```

Dev launchers live under `scripts/launchers/`. Production builds use:

```bash
poetry run python scripts/build/build_project.py
```

See [docs/publication/RELEASE_PROCESS.md](docs/publication/RELEASE_PROCESS.md) and [docs/development/BUILD_GRAPH.md](docs/development/BUILD_GRAPH.md).

---

## Versioning policy

| Field | Authority |
|-------|-----------|
| Product release (**1.0.1**) | `AstroApp/app.json` / `engine/engine_version.py` |
| Engine contract | **v1** (frozen public API) |
| WASM engine | **1.0.0** |
| Calendar artifact | **calendar_v1-1-1** |

Release candidates are named `OraeAevara-<product-version>`.

---

## Release & verification

| Document | Purpose |
|----------|---------|
| [VERIFYING_ORAE_RELEASES.md](docs/publication/VERIFYING_ORAE_RELEASES.md) | SHA-256, GPG, snapshot & Runtime identity |
| [RELEASE_PROCESS.md](docs/publication/RELEASE_PROCESS.md) | BUILD_GRAPH → Snapshot → REL → Candidate → Release |
| [PROJECT_ARCHITECTURE.md](docs/publication/PROJECT_ARCHITECTURE.md) | Human architecture map |
| [PHASE_F_RELEASE_CERTIFICATION.md](docs/development/PHASE_F_RELEASE_CERTIFICATION.md) | Production certification layer |

---

## Licensing

| Document | Purpose |
|----------|---------|
| [LICENSE](LICENSE) | Source-available, all-rights-reserved |
| [Third-party licenses](docs/archive/ORAE_AEVARA_THIRD_PARTY_LICENSES.md) | Bundled components |

Copyright © 2026 **Alien-Archaean Compositor**. Author: **Owen Archaea**. All rights reserved.

---

## Security

Report vulnerabilities per [SECURITY.md](SECURITY.md). Do not file public issues with exploit detail before coordinated disclosure.

---

## Documentation index

| Topic | Document |
|-------|----------|
| Publication verifying releases | [docs/publication/VERIFYING_ORAE_RELEASES.md](docs/publication/VERIFYING_ORAE_RELEASES.md) |
| Repository constitution | [docs/architecture/REPOSITORY_CONSTITUTION.md](docs/architecture/REPOSITORY_CONSTITUTION.md) |
| BUILD_GRAPH | [docs/development/BUILD_GRAPH.md](docs/development/BUILD_GRAPH.md) |
| Cosmology | [COSMOLOGY/README.md](COSMOLOGY/README.md) |
| Calendar | [CALENDAR/README.md](CALENDAR/README.md) |
| Engine contract | [engine/ENGINE_CONTRACT_v1.md](engine/ENGINE_CONTRACT_v1.md) |
| CHANGELOG | [CHANGELOG.md](CHANGELOG.md) |
