# Orae Aevara — Third-Party Licenses and Attribution

**Phase:** 21.3  
**Product version:** v1.0.1  
**Date:** 2026-06-27  
**Scope:** Read-only audit — no dependency changes

This document records third-party software bundled with or used to build Orae Aevara, and the attribution requirements for public redistribution of source and release binaries.

Orae Aevara itself is **not** open source. See [LICENSE](../LICENSE). Third-party components listed here retain their original licenses.

---

## Summary by distribution channel

| Channel | Third-party content | License obligation |
|---------|---------------------|-------------------|
| **Windows release** (portable / installer) | Embedded CPython + pinned Python packages + static frontend bundle + ELP reference data | Include third-party license texts in `runtime/python/` site-packages; reproduce attributions in release notes |
| **Source repository** | Same runtime closure (via Poetry lock) + Expo/React dev tree + reference data | This document + upstream LICENSE files in dependencies when installed locally |
| **Developer-only** | pytest, Node toolchain, build tools | Not shipped to end users; attribution not required in release bundle |

---

## 1. Embedded CPython (Windows release)

| Property | Value |
|----------|-------|
| Component | CPython embeddable distribution |
| Version | 3.10.11 (win-amd64) |
| Source | https://www.python.org/downloads/release/python-31011/ |
| License | [Python Software Foundation License Version 2](https://docs.python.org/3/license.html) |
| Shipped in | `runtime/python/` (release package); `embedded_python/` (developer build tree, gitignored) |
| Build script | `scripts/build_embedded_python.py` |

**Attribution requirement:** Reproduce PSF license text. CPython source distributions include `LICENSE` in the official embeddable ZIP. Release builds should retain upstream license files under the embedded Python root.

**Notes:** Standard library and `python.exe` / `python310.dll` are part of the official embeddable package. Orae Aevara does not modify CPython itself.

---

## 2. Python runtime packages (API server)

Pinned in `scripts/requirements-embedded.txt` and `packaging/runtime_manifest.json`. Installed into embedded Python at **build time only**.

| Package | Version | License (typical) | Role |
|---------|---------|-------------------|------|
| **fastapi** | 0.136.3 | MIT | HTTP API framework |
| **uvicorn** | 0.48.0 | BSD-3-Clause | ASGI server |
| **starlette** | 1.2.1 | BSD-3-Clause | ASGI toolkit (FastAPI dependency) |
| **pydantic** | 2.13.4 | MIT | Data validation / serialization |
| **pydantic-core** | 2.46.4 | MIT | Pydantic Rust core |
| **anyio** | 4.13.0 | MIT | Async I/O abstraction |
| **click** | 8.4.1 | BSD-3-Clause | CLI utilities (uvicorn) |
| **h11** | 0.16.0 | MIT | HTTP/1.1 protocol |
| **httptools** | 0.8.0 | MIT | HTTP parser (uvicorn optional) |
| **websockets** | 16.0 | BSD-3-Clause | WebSocket support |
| **watchfiles** | 1.2.0 | MIT | File watching (uvicorn reload; not used at runtime in release) |
| **idna** | 3.17 | BSD-3-Clause | Internationalized domain names |
| **python-dotenv** | 1.2.2 | BSD-3-Clause | Environment file loading |
| **pyyaml** | 6.0.3 | MIT | YAML parsing |
| **typing-extensions** | 4.15.0 | PSF-2.0 | Backported typing |
| **typing-inspection** | 0.4.2 | MIT | Typing introspection |
| **annotated-types** | 0.7.0 | MIT | Pydantic typing helpers |
| **annotated-doc** | 0.0.4 | MIT | FastAPI annotation docs |
| **colorama** | 0.4.6 | BSD-3-Clause | Windows terminal colors |
| **exceptiongroup** | 1.3.1 | MIT | Exception groups (Python 3.10) |

**Windows-only (not in Linux/macOS embedded closure):** `uvloop` may appear in Poetry dev lock for non-Windows platforms; the embedded Windows build uses the standard uvicorn event loop.

**Attribution requirement:** Each wheel/sdist in `site-packages` includes `METADATA` with `License` field and often a `LICENSE` file in the package directory. For release compliance, maintainers should:

1. Preserve `site-packages/` license files in the embedded runtime tree
2. Optionally generate a consolidated `THIRD_PARTY_NOTICES.txt` in the release bundle (future automation)

**Primary upstream references:**

- FastAPI: https://github.com/tiangolo/fastapi
- Uvicorn: https://github.com/encode/uvicorn
- Pydantic: https://github.com/pydantic/pydantic

---

## 3. Python development / test packages (not shipped)

Installed via `poetry install` for contributors. **Not** included in Windows release `runtime/python/`.

| Package | Purpose | License (typical) |
|---------|---------|-------------------|
| pytest | Test runner | MIT |
| pluggy | pytest plugin system | MIT |
| iniconfig | pytest config | MIT |
| packaging | Version parsing | Apache-2.0 OR BSD-2-Clause |
| pygments | Syntax highlighting (pytest) | BSD-2-Clause |
| tomli | TOML parsing (Python 3.10) | MIT |

No release attribution required for these packages.

---

## 4. Expo / React Native frontend (build-time source)

The production UI is a **static web export** in `frontend/dist/`. Node.js and npm are **developer dependencies only** — not required at end-user runtime (Phase 20.5).

Source: `AstroApp/package.json` and `AstroApp/package-lock.json`.

### Production dependencies (baked into static export)

| Package | Version (approx.) | License (typical) | Role |
|---------|-------------------|-------------------|------|
| **expo** | ~56.0.8 | MIT | Application framework |
| **expo-router** | ~56.2.8 | MIT | File-based routing |
| **react** | 19.2.3 | MIT | UI library |
| **react-dom** | 19.2.3 | MIT | Web DOM renderer |
| **react-native** | 0.85.3 | MIT | Cross-platform UI primitives |
| **react-native-web** | ~0.21.0 | MIT | Web adapter for React Native |
| **react-native-gesture-handler** | ~2.31.1 | MIT | Gestures |
| **react-native-reanimated** | 4.3.1 | MIT | Animations |
| **react-native-screens** | 4.25.2 | MIT | Native screen containers |
| **react-native-safe-area-context** | ~5.7.0 | MIT | Safe area insets |
| **react-native-worklets** | 0.8.3 | MIT | Reanimated worklets |
| **@expo/ui** and expo-* modules | ~56.x | MIT | Expo platform modules |

### Dev dependencies (not in static export)

| Package | Version | License |
|---------|---------|---------|
| typescript | ~6.0.3 | Apache-2.0 |
| @types/react | ~19.2.2 | MIT |

**Attribution requirement:** Expo and React ecosystems are predominantly **MIT licensed**. The static export bundles minified JavaScript; upstream licenses apply to the incorporated code. For public source publication:

- Retain `AstroApp/package-lock.json` for reproducibility
- Do not remove `node_modules/*/LICENSE` files in developer environments
- Release binaries ship `frontend/dist/` only — no `node_modules/` in end-user package

**Primary upstream references:**

- Expo: https://expo.dev · https://github.com/expo/expo
- React: https://react.dev · https://github.com/facebook/react
- React Native: https://reactnative.dev · https://github.com/facebook/react-native

---

## 5. Astronomical reference data

### ELP 2000-82B lunar coefficients

| Property | Value |
|----------|-------|
| Location | `DATA/reference/elp82b/` (ELP1–ELP36) |
| Origin | IMCCE — Observatoire de Paris |
| Catalog | CDS VI/79 |
| Provenance doc | `DATA/reference/elp82b/README` |

Scientific references (Chapront-Touzé & Chapront, *Astronomy & Astrophysics*, 1983, 1988).

**Attribution requirement:** Academic/scientific citation of the ELP theory is appropriate. The README in `elp82b/` documents authors and institutional contact. Orae Aevara uses coefficient files for lunar ephemeris computation; it does not redistribute Fortran reference programs from the CDS archive beyond the coefficient series required by the engine.

### VSOP87 planetary ephemeris

| Property | Value |
|----------|-------|
| Location | Coefficients embedded in `COSMOLOGY/ephemeris/` |
| Origin | Bureau des Longitudes / VSOP87 theory |
| License character | Published astronomical theory; cite original VSOP87 papers in scientific use |

### NASA/JPL Horizons validation vectors

| Property | Value |
|----------|-------|
| Location | `DATA/horizons/` |
| Use | Observatory cross-check / audit routes only |
| License character | NASA-generated ephemeris exports used for validation; not on primary UI hot path |

---

## 6. Build and packaging tools (maintainer host only)

Not redistributed inside release binaries except where noted.

| Tool | License | Notes |
|------|---------|-------|
| Poetry | MIT | Developer dependency lock |
| Inno Setup 6 | Inno Setup License (free for non-commercial/commercial) | Produces `OraeAevara_Setup.exe` |
| .NET Framework `csc.exe` | Microsoft | Compiles `OraeAevara.exe` stub with metadata |
| Pillow (Poetry venv) | HPND / MIT-like | Icon generation only |

---

## 7. Orae Aevara original code

All directories outside third-party `site-packages` and upstream Expo/React bundles — including `COSMOLOGY/`, `CALENDAR/`, `api/`, `AstroApp/src/`, `scripts/`, and certified calendar artifacts — are **Copyright © 2026 Orae Aevara Project, all rights reserved**.

See [LICENSE](../LICENSE).

---

## 8. Compliance checklist for release maintainers

Before publishing a GitHub Release or installer:

- [ ] Embedded `runtime/python/` retains upstream `LICENSE` for CPython
- [ ] `site-packages/*/METADATA` license fields intact
- [ ] Root `LICENSE.txt` (Orae Aevara terms) included in release bundle
- [ ] `docs/ORAE_AEVARA_v1_0_1_RELEASE.md` or release notes mention third-party runtime
- [ ] This document linked from README
- [ ] No OSI open-source license applied to Orae Aevara original code

---

## 9. Audit method

This audit was performed in Phase 21.3 by:

1. Reading `packaging/runtime_manifest.json` locked closure
2. Reading `scripts/requirements-embedded.txt`
3. Reading `poetry.lock` and `AstroApp/package.json`
4. Reading `DATA/reference/elp82b/README`
5. Cross-referencing Phase 20.6 embedded runtime documentation

No dependency versions were changed. No `pip install` or `npm install` was executed as part of this audit.

---

## Related documents

- [LICENSE](../LICENSE)
- [ORAE_AEVARA_RUNTIME_DEPENDENCIES.md](ORAE_AEVARA_RUNTIME_DEPENDENCIES.md)
- [ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md](ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md)
- [ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md](ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md)
