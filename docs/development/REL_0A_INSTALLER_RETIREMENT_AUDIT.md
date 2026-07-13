# REL-0A — Legacy Installer Retirement & Repository Audit

| Field | Value |
|-------|-------|
| **Program** | REL-0 — Installer & Release Engineering 1.0 |
| **Phase** | REL-0A — Legacy Installer Retirement Audit |
| **Status** | Audit complete (read-only + OBS-3G2-D report relocation only) |
| **Authority** | Runtime 1.0 / Calendar 1.0 / COSMOLOGY Frozen |
| **Date** | 2026-07-12 |
| **Installer V2** | Not begun — out of scope |

---

## Executive Summary

Installer Pipeline **V1 is retired** and frozen under `_archive/installer_pipeline_v1/` (`V1_RETIREMENT.md`). Production authority today ends at a **desktop artifact build** — there is **no active installer assembly** in the live tree.

| Finding | Status |
|---------|--------|
| Authoritative build | `scripts/build/build_project.py` → `dist/artifacts/desktop/tauri/OraeAevara.exe` |
| Installer V1 | Archived; retirement guard `buildlib/v1_retired.py` active |
| Installer V2 | **Not implemented** |
| Live `packaging/` | Orphan templates (AppImage/Flatpak/launchers/macOS shell) — not wired to `build_project` |
| Stale docs | Several live docs still describe V1 installers as current |
| CI | Runtime invariants only — no release/installer publish workflow |
| OBS-3G2-D reports | **Moved** to permanent archive `docs/development/archive/runtime/OBS-3G2-D/` |

**Repository readiness for REL-1:** Conditionally ready. No science/Runtime blockers. Documentation and orphan packaging cleanup should be planned in REL-1 before claiming a clean installer foundation.

---

## Installer Inventory

### Archive — Installer Pipeline V1 (Keep; do not restore)

| Path | Notes |
|------|-------|
| `_archive/installer_pipeline_v1/` | Full V1 tree |
| `_archive/installer_pipeline_v1/V1_RETIREMENT.md` | Authoritative retirement record |
| `_archive/installer_pipeline_v1/README.md` | Archive index |
| `_archive/installer_pipeline_v1/scripts/build_windows_installer.py` | Inno Setup assembly |
| `_archive/installer_pipeline_v1/scripts/build_orae_aevara_package.py` | Package orchestration |
| `_archive/installer_pipeline_v1/scripts/build_orae_aevara_exe.py` | EXE packaging |
| `_archive/installer_pipeline_v1/scripts/validate_windows_installer_protocol.py` | Installer protocol tests |
| `_archive/installer_pipeline_v1/scripts/validate_installation.py` | Post-install validation |
| `_archive/installer_pipeline_v1/packaging/windows/OraeAevara.iss` | Inno Setup script |
| `_archive/installer_pipeline_v1/packaging/windows/OraeAevaraLauncher.cs` | C# launcher |
| `_archive/installer_pipeline_v1/release/**` | FPR, seal, provenance, manifests, clean_16_legacy |

**Classification:** Archive · V1 · **Keep**

### Archive — Experimental / Phase 20–27 builders (Keep)

Duplicate or superseded copies under `_archive/experimental_builds/scripts/`, including:

- `build_windows_installer.py`, `build_orae_aevara_package.py`, `build_linux_*.py`
- `build_android_release.py`, `build_ios_release.py`, `stage_release_tree.py`
- `ci_release_gate.py`, `github_release_publish.py`, `sign_distribution.py`
- `aevaran_installer_update_manager.py`, `validate_windows_installer_protocol.py`
- `_archive/experimental_builds/packaging_build/*`

Also: `_archive/legacy_runtime/**` release trees, `_archive/ci_reports/**` installer audits, `_archive/astroapp_v1_runtime/installerBoot.ts`.

**Classification:** Archive · mostly V1-era · **Keep**

### Live tree — Active (Keep)

| Path | Role | Class |
|------|------|-------|
| `scripts/build/build_project.py` | Master build entry | Active |
| `scripts/build/build_wasm_engine.py` | WASM / Calendar backend | Active |
| `scripts/build/stage_mobile_wasm.py` | Mobile WASM mirror | Active |
| `scripts/build/build_pyodide_cosmology_bundle.py` | Cosmology backend | Active |
| `scripts/build/assemble_uaec.py` / `assemble_runtime_bundle.py` | Bundle assembly | Active |
| `scripts/build/build_static_frontend.py` | Static UI | Active |
| `scripts/build/build_tauri_release.py` | Desktop shell | Active |
| `scripts/build/tauri_bundle.py` | Tauri helper | Active |
| `scripts/build_project.py` | Root wrapper → `scripts/build/` | Active (compat) |
| `buildlib/*` | Shared build library | Active |
| `buildlib/v1_retired.py` | Raises if V1 entry points invoked | Active guard |
| `release/v1_retired.py` | Shim → buildlib | Active shim |
| `docs/development/BUILD_GRAPH.md` | Authoritative build law | Active |
| `tauri/` | Desktop shell sources | Active |
| `.github/workflows/runtime-invariants.yml` | Runtime CI (not installer) | Active |
| `contract/release/*.json` | Frozen release contract artifacts | Active (data) |
| `contract/installer/installer_runtime_contract.json` | Contract remnant | Active (data) / review in REL-1 |

### Live tree — Legacy / orphan (Archive or Replace-in-REL-1)

| Path | Class | Disposition |
|------|-------|-------------|
| `packaging/README.md` | Legacy (still describes Inno + V1 scripts) | Replace-in-REL-1 |
| `packaging/linux/appimage/*` | Legacy templates | Archive / Replace-in-REL-1 |
| `packaging/linux/flatpak/*` | Legacy templates | Archive / Replace-in-REL-1 |
| `packaging/macos/build_macos.sh` | Legacy shell | Archive / Replace-in-REL-1 |
| `packaging/launchers/*` | Legacy sealed-installer launchers | Archive |
| `packaging/windows/OraeAevara.ico` | Icon remnant (no live `.iss`) | Keep asset or Archive with V2 |
| `scripts/build/build_release_all.py` | Deprecated alias → `build_project` | Replace-in-REL-1 (delete or hard-error) |
| `scripts/audit/validate_installation.py` | Retired stub | Keep stub or Remove after sweep |
| `release/*` (non-guard shims) | Shim layer to buildlib | Keep until import migration |
| `AstroApp/assets/distribution/runtime_manifest.json` | Likely V1-era distribution asset | Review / Archive if unused |
| `legacy/packaging/**`, `legacy/tools/packaging/**` | Pre-V1 / FastAPI packaging | Keep under legacy |
| `tests/release/test_installer_c7.py` | Installer seal tests | Replace-in-REL-1 / gate |
| `tests/release/test_phase26d1_installer_seal.py` | Seal-era tests | Replace-in-REL-1 / gate |
| `tests/windows/windows_installer_validation_vectors.json` | Installer vectors | Archive |
| `AstroApp/tests/test_phase_10_9g_installer_binding.ts` | Installer binding | Archive / Replace-in-REL-1 |
| `contract/update/*` | Update-channel JSON without live tooling | Keep data; Replace-in-REL-1 tooling |

### Technologies searched

| Tech | Live implementation? |
|------|----------------------|
| Inno Setup | Archive `.iss` only |
| NSIS | None |
| WiX / MSI | None |
| AppImage / Flatpak | Templates only (no live builders) |
| DMG / macOS | Shell script only |
| APK / AAB / IPA | Archive builders only |
| Snap / Winget package / Chocolatey / Homebrew formula | None (host tool docs only) |
| Notarization / code signing pipeline | Docs + archived `sign_distribution.py` only |
| Updater | Contract JSON + archived managers |

---

## Build Pipeline Inventory

### Authoritative path (source → executable)

```
scripts/build/build_project.py
  → build_wasm_engine.py          → dist/artifacts/wasm/engine.wasm
  → stage_mobile_wasm.py          → AstroApp/assets/wasm/
  → build_pyodide_cosmology_bundle / UAEC assembly
  → build_static_frontend.py      → dist/artifacts/frontend/
  → build_tauri_release.py        → dist/artifacts/desktop/
       └─ dist/artifacts/desktop/tauri/OraeAevara.exe
```

**Law:** `docs/development/BUILD_GRAPH.md`  
**END** — no installer, no staging tree mutation, no V1 sealing in this chain.

### Deprecated / non-authoritative entry points

| Entry | Status |
|-------|--------|
| `scripts/build/build_release_all.py` | Deprecated alias → `build_project` |
| `scripts/build_release_all.py` | Root wrapper to alias |
| Live `packaging/**` builders | **None** — templates only |
| `_archive/installer_pipeline_v1/scripts/*` | Frozen; must not regain authority |
| Docs claiming `build_windows_installer.py` / `stage_release_tree.py` as live | **Stale** — scripts removed from `scripts/` |

### Duplicate build logic

- CLEAN-17 root wrappers vs `scripts/build/*` (intentional shims).
- Archived V1 scripts duplicated under `_archive/experimental_builds/scripts/`.
- Live Linux packaging templates without corresponding live Python builders.

---

## Documentation Inventory

### Active / governing

| Document | Role |
|----------|------|
| `docs/development/BUILD_GRAPH.md` | Authoritative minimal build |
| `docs/architecture/PROJECT_TOPOLOGY.md` | V1 retired; V2 reserved |
| `docs/runtime/*` | Runtime 1.0 law |
| `_archive/installer_pipeline_v1/V1_RETIREMENT.md` | V1 retirement record |

### Live but conflicting / stale (Replace-in-REL-1)

| Document | Conflict |
|----------|----------|
| `docs/development/ORAE_AEVARA_BUILD_PIPELINE.md` | Still describes V1 installer chain |
| `docs/development/ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md` | APK/AAB/installer checklist |
| `docs/development/RELEASE_TOOLCHAIN_SETUP.md` | Winget/Homebrew/Flatpak/installer scripts |
| `packaging/README.md` | Claims live Inno + missing scripts |
| Parts of `docs/architecture/REPOSITORY_CONSTITUTION.md` | Packaging/scripts section may still name V1 |
| Root `README.md` platform claims | May overstate packaged installers vs artifact-only reality |

### Historical / archived packaging docs

Under `docs/archive/`: Phase 20.x packaging/distribution/installer verification, Linux distribution, code signing, publication, packaging inventory, v1.0.1 release notes.

Under `docs/development/archive/runtime/pre-freeze/`: superseded distribution specifications.

---

## GitHub / CI Inventory

| Item | Status |
|------|--------|
| `.github/workflows/runtime-invariants.yml` | **Active** — Runtime invariants only |
| Release / installer / notarize / store publish workflows | **Absent** |
| Archived `ci_release_gate.py`, `github_release_publish.py` | Archive only |
| `_archive/ci_reports/**` | Historical installer/distribution reports |

No obsolete **live** installer CI workflow was found (already removed). Risk is **stale documentation**, not an active rogue pipeline.

---

## Cleanup Candidates

### Safe to archive (from live tree → `_archive/` or docs archive) — REL-1 action

- `packaging/linux/appimage/**`
- `packaging/linux/flatpak/**`
- `packaging/macos/build_macos.sh`
- `packaging/launchers/**`
- Stale release checklists / toolchain docs (after rewriting pointers to `BUILD_GRAPH.md`)
- Installer-oriented tests that import archived producers (or mark skipped)

### Safe to remove (after reference sweep) — REL-1 action

- Deprecated `build_release_all` alias (optional hard-error stub)
- Retired `validate_installation` stubs if no remaining importers
- Unused `AstroApp/assets/distribution/*` if confirmed unreferenced

### Must remain

- Entire `_archive/installer_pipeline_v1/`
- `buildlib/v1_retired.py` + shims until V2 exists
- `scripts/build/*` authoritative chain
- `docs/development/BUILD_GRAPH.md`
- Runtime docs + certificate
- `tauri/` desktop shell
- Runtime CI workflow

### Replace during REL-1 / V2

- Real Installer Pipeline V2 (greenfield)
- Packaging README and public release checklist aligned to artifact-only → installer truth
- Update-channel tooling if product still requires it

---

## Repository Organization

### OBS-3G2-D permanent home (completed this phase)

| Report | Permanent path |
|--------|----------------|
| D-1 | `docs/development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE1_AUDIT.md` |
| D-2 | `docs/development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE2_DOCUMENTATION_CONSOLIDATION.md` |
| D-3 | `docs/development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE3_RUNTIME_TERMINOLOGY_POLISH.md` |
| D-4 | `docs/development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE4_RUNTIME_CLOSURE_VALIDATION.md` |
| D-5 | `docs/development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE5_RUNTIME_CLOSURE_REPORT.md` |
| Index | `docs/development/archive/runtime/OBS-3G2-D/README.md` |

**Report contents were not altered** — `git mv` only. Cross-links updated in:

- `docs/runtime/RUNTIME_1_0_HISTORY.md`
- `docs/development/archive/runtime/README.md`
- `scripts/runtime_docs_validate.py` (archive marker + “D-phase must be archived” rule)

`RUNTIME_DOCS_VALIDATE_OK` verified after relocation.

### Additional loose documentation noted (not moved)

| Item | Note |
|------|------|
| `docs/development/ORAE_AEVARA_BUILD_PIPELINE.md` | Stale V1 narrative — REL-1 rewrite/archive |
| `docs/development/ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md` | Stale — REL-1 |
| `docs/development/RELEASE_TOOLCHAIN_SETUP.md` | Stale — REL-1 |
| `docs/runtime/RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md` | Still may say OBS-3G2-D “in progress” — docs polish later (not installer) |

No other cleanup was performed.

---

## REL-1 Readiness

### Ready to begin?

**Yes, with documentation/packaging hygiene as first REL-1 tasks** — not as blockers to starting the program charter.

### Blockers (none for science / Runtime)

| Blocker class | Present? |
|---------------|----------|
| Runtime / Bundle / Witness incomplete | No |
| V1 still authoritative in code | No (archived + guard) |
| Competing live installer builder | No |
| Installer V2 already partially conflicting | No (absent) |

### Recommended REL-1 prerequisites (process, not hard stops)

1. Stamp or rewrite stale packaging/release docs to match `BUILD_GRAPH.md`.
2. Decide fate of orphan `packaging/` templates (archive vs seed for V2).
3. Triage installer-era tests that call archived scripts.
4. Keep V1 retirement guard until V2 ships.

---

## Runtime Integrity

| Asset | Status |
|-------|--------|
| Runtime | **Untouched** (docs links + validator only) |
| Bundle | **Untouched** |
| Witness | **Untouched** |
| Calendar | **Untouched** |
| COSMOLOGY | **Untouched** |
| Scientific behavior | **Unchanged** |
| Installer V2 | **Not created** |
| Build behavior | **Unchanged** |
| Bundle regeneration | **Not performed** |

Permitted actions only:

1. Relocate OBS-3G2-D reports to permanent archive home.
2. Publish this audit document.
3. Minimal link/validator updates required for that relocation.

---

## Disposition Matrix (summary)

| Category | Action |
|----------|--------|
| `_archive/installer_pipeline_v1/**` | **Keep** (frozen) |
| `_archive/experimental_builds/**` release/installer scripts | **Keep** |
| `scripts/build/build_project.py` chain | **Keep** |
| `buildlib/v1_retired.py` | **Keep** until V2 |
| Live `packaging/**` orphans | **Archive** or **Replace-in-REL-1** |
| Stale release docs | **Replace-in-REL-1** |
| Deprecated `build_release_all` | **Replace-in-REL-1** |
| Installer-era tests | **Replace-in-REL-1** / archive |
| OBS-3G2-D reports | **Keep** (now permanently archived) |

---

## Conclusion

REL-0A confirms Installer Pipeline V1 is fully retired from production authority. The repository builds a certified desktop **artifact**, not a V1 installer. Remnants are archival trees, orphan packaging templates, stale documentation, and historical tests. OBS-3G2-D closure reports now reside beside sibling Runtime history under `docs/development/archive/runtime/OBS-3G2-D/`.

**Installer Pipeline V2 must not begin by resurrecting V1.** REL-1 should establish clean release infrastructure on the current `BUILD_GRAPH.md` foundation.
