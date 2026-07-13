# REL-0B — Repository Hygiene & Legacy Retirement

| Field | Value |
|-------|-------|
| **Program** | REL-0 — Installer & Release Engineering 1.0 |
| **Phase** | REL-0B — Repository Hygiene & Legacy Retirement |
| **Status** | Complete |
| **Authority** | Runtime 1.0 Certified (R-5F) |
| **Prerequisites** | REL-0A complete; Runtime / Calendar / COSMOLOGY frozen |
| **Date** | 2026-07-12 |
| **Installer V2** | Not begun — no implementation created |

---

## Executive Summary

REL-0B removed live-tree ambiguity left after Installer Pipeline V1 retirement.

| Outcome | Result |
|---------|--------|
| Orphan packaging templates | Archived under `_archive/installer_pipeline_v1/orphaned_live_packaging/` |
| V1 release documentation | Archived under `docs/archive/rel0b_retired_release_docs/` |
| Deprecated `build_release_all` aliases | Archived; live stubs refuse execution and point to `build_project.py` |
| Installer-era tests | Archived under `_archive/installer_pipeline_v1/orphaned_live_tests/` |
| Live `packaging/` | Seed icon only + README stating V2 has not begun |
| Production build | **Unchanged** — `BUILD_GRAPH.md` / `build_project.py` remain sole authority |

**Installer Pipeline V2 has no implementation in this repository.**

The live answer to “which installer script is real?” is now:

> **None. Installer V2 begins at REL-1.**

---

## Archived

### Packaging (from live `packaging/`)

| Relocated path | Reason |
|----------------|--------|
| `_archive/.../orphaned_live_packaging/linux/` | AppImage + Flatpak templates not wired to `build_project` |
| `_archive/.../orphaned_live_packaging/macos/` | Orphan `build_macos.sh` |
| `_archive/.../orphaned_live_packaging/launchers/` | V1 sealed-installer launchers |
| `_archive/.../orphaned_live_packaging/README.md` | Former live packaging narrative presenting V1 as active |
| `_archive/.../orphaned_live_packaging/ARCHIVE_NOTICE.md` | Index (new) |

### Documentation

| Relocated path | Reason |
|----------------|--------|
| `docs/archive/rel0b_retired_release_docs/ORAE_AEVARA_BUILD_PIPELINE.md` | Presented V1 build+installer chain as current |
| `docs/archive/rel0b_retired_release_docs/ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md` | Installer / multi-platform release checklist |
| `docs/archive/rel0b_retired_release_docs/RELEASE_TOOLCHAIN_SETUP.md` | Toolchain doc citing retired installer scripts |
| `docs/archive/rel0b_retired_release_docs/README.md` | Index (new) |

### Deprecated wrappers

| Relocated path | Reason |
|----------------|--------|
| `_archive/.../orphaned_live_scripts/build_release_all.py` | Former `scripts/build/` alias that still invoked production build under a retired name |
| `_archive/.../orphaned_live_scripts/build_release_all.root.py` | Former root wrapper |

### Installer-era tests

| Relocated path | Reason |
|----------------|--------|
| `.../orphaned_live_tests/release/test_installer_c7.py` | V1 installer artifact tests |
| `.../orphaned_live_tests/release/test_phase26d1_installer_seal.py` | V1 seal / launcher tests |
| `.../orphaned_live_tests/release/test_canonical_install.py` | Install manifest / install-root tests |
| `.../orphaned_live_tests/release/test_phase26d2_offline_seal.py` | Staged release-tree seal tests |
| `.../orphaned_live_tests/windows/windows_installer_validation_vectors.json` | Windows installer protocol vectors |
| `.../orphaned_live_tests/astroapp/test_phase_10_9g_installer_binding.ts` | Installer-named binding test (no longer live) |
| `.../orphaned_live_tests/ARCHIVE_NOTICE.md` | Index (new) |

---

## Removed / retired at live entry points

| Live path | Action | Reason |
|-----------|--------|--------|
| `scripts/build/build_release_all.py` | Replaced with exit-2 retirement stub | Name implied a second production orchestrator |
| `scripts/build_release_all.py` | Replaced with exit-2 retirement stub | Root alias to retired name |
| `AstroApp/package.json` scripts | Removed `test:phase-10-9g-installer-binding`, `test:windows-installer-validation`, `query:installed-wasm` | Pointed at archived / missing installer tooling |

**Production `build_project.py` behavior was not modified.**

`scripts/audit/validate_installation.py` already raised `InstallerPipelineV1RetiredError` — left as an explicit live retirement guard.

---

## Preserved (production)

| Component | Role |
|-----------|------|
| `docs/development/BUILD_GRAPH.md` | Sole production build authority |
| `scripts/build/build_project.py` | Master orchestrator |
| `scripts/build/build_wasm_engine.py` | WASM / Calendar backend |
| `scripts/build/stage_mobile_wasm.py` | Mobile WASM mirror |
| `scripts/build/build_pyodide_cosmology_bundle.py` | Cosmology backend |
| `scripts/build/assemble_uaec.py` / `assemble_runtime_bundle.py` | Bundle assembly |
| `scripts/build/build_static_frontend.py` | Static UI |
| `scripts/build/build_tauri_release.py` | Desktop shell |
| `scripts/build/tauri_bundle.py` | Tauri helper |
| `scripts/build/pack_wasm_calendar_artifact.py` | Calendar WASM pack |
| `scripts/build/export_transport_constants.py` | Transport constants |
| `buildlib/*` | Shared build library |
| `buildlib/v1_retired.py` | V1 retirement guard |
| `release/v1_retired.py` | Shim to guard |
| `tauri/` | Desktop shell sources |
| `.github/workflows/runtime-invariants.yml` | Runtime CI |
| `_archive/installer_pipeline_v1/` | Full V1 forensic archive |
| `packaging/windows/OraeAevara.ico` | Intentional V2 seed asset |
| Production `tests/release/*` remaining | Lock / frontend / phase-27 artifact contracts (non-installer) |

---

## Documentation Cleanup

### Retired / archived (no longer presented as active)

- `ORAE_AEVARA_BUILD_PIPELINE.md`
- `ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md`
- `RELEASE_TOOLCHAIN_SETUP.md`
- Former live `packaging/README.md`

### Updated pointers (live docs)

| Document | Change |
|----------|--------|
| `README.md` | Build authority → `BUILD_GRAPH.md`; retired docs folder linked |
| `docs/development/README_FIRST_RUN.md` | Release section → `build_project.py` only |
| `docs/archive/README.md` | Active table corrected; REL-0B retired folder indexed |
| `packaging/README.md` | New stub: seed assets only; V2 not begun |
| `tauri/README_TAURI.md` | Removed `build_release_all` installer claim |

---

## Repository Layout (release-related, live)

```
packaging/
  README.md                 # V2 not begun; seed-only notice
  windows/
    OraeAevara.ico          # intentional V2 seed

scripts/build/
  build_project.py          # AUTHORITATIVE
  build_wasm_engine.py
  stage_mobile_wasm.py
  build_pyodide_cosmology_bundle.py
  assemble_uaec.py
  assemble_runtime_bundle.py
  build_static_frontend.py
  build_tauri_release.py
  tauri_bundle.py
  pack_wasm_calendar_artifact.py
  export_transport_constants.py
  build_release_all.py      # retirement stub only (exit 2)

scripts/build_release_all.py  # retirement stub only (exit 2)

docs/development/
  BUILD_GRAPH.md            # sole production build law
  REL_0A_INSTALLER_RETIREMENT_AUDIT.md
  REL_0B_REPOSITORY_HYGIENE.md

_archive/installer_pipeline_v1/
  V1_RETIREMENT.md
  … (full V1 tree)
  orphaned_live_packaging/
  orphaned_live_tests/
  orphaned_live_scripts/

docs/archive/rel0b_retired_release_docs/
```

**Installer Pipeline V2 implementation:** none.

---

## REL-1 Readiness

### Prepared for REL-1 — Release Infrastructure?

**Yes.**

The live repository no longer presents an active installer pipeline. Design-only REL-1 work can begin without competing V1 scripts in `scripts/build/` or live packaging templates.

### Remaining concerns (non-blocking)

| Concern | Note |
|---------|------|
| Some `AstroApp/package.json` scripts still name archived Phase 20–27 gates | Broader than installer; not V1 builders in `scripts/build/` — optional later cleanup |
| `release/` compatibility shims | Still present for historical module imports; not a second build chain |
| `contract/update/*`, `contract/installer/*` | Data remnants; REL-1 may define whether V2 reuses them |
| Stale mentions in `docs/architecture/REPOSITORY_CONSTITUTION.md` / other deep docs | May still name `build_release_all` historically — polish in REL-1 docs pass if desired |
| `legacy/packaging/**` | Intentionally left under `legacy/` (pre-V1 FastAPI era) |

None of these restore Installer V1 authority.

---

## Runtime Integrity

| Asset | Status |
|-------|--------|
| Runtime | **Untouched** |
| Bundle | **Untouched** (not regenerated) |
| Witness | **Untouched** |
| Calendar | **Untouched** |
| COSMOLOGY | **Untouched** |
| Observatory / AstroApp behavior | **Untouched** (test script pointers only) |
| Scientific behavior | **Unchanged** |
| `BUILD_GRAPH.md` production logic | **Unchanged** |
| `build_project.py` | **Unchanged** |
| Tauri build sources | **Unchanged** (README note only) |
| Runtime CI | **Unchanged** |
| Installer V2 | **Not created** |

---

## Success Criteria Checklist

| Criterion | Met? |
|-----------|------|
| Installer Pipeline V1 exists only as historical archive | **Yes** |
| Live repository contains only production build infrastructure (+ seed icon) | **Yes** |
| No live documentation presents V1 as active authority | **Yes** (primary surfaces corrected) |
| No Installer V2 implementation exists | **Yes** |
| Clean foundation for Release Engineering 1.0 / REL-1 | **Yes** |

---

## Next phase

**REL-1 — Release Infrastructure** (design only): installer contract, directory layout, manifest format, signing strategy, build graph.

No installers yet.
