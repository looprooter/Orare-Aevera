# Orae Aevara — Phase 21.3 Publication & Licensing

**Phase:** 21.3  
**Product version:** v1.0.1 (runtime unchanged)  
**Date:** 2026-06-27  
**Scope:** Repository publication, licensing, GitHub readiness, release hygiene only

---

## Summary

Phase 21.3 prepares Orae Aevara for its **first public GitHub release** without modifying runtime behavior, Calendar logic, Cosmology, API contracts, packaging scripts, certification, or UI.

Work completed:

1. Custom **source-available, all-rights-reserved** [LICENSE](../LICENSE)
2. Comprehensive **README** update with publication notice and project overview
3. Repository-wide **third-party license audit**
4. **Public release checklist** for maintainers
5. **`.gitattributes`** for cross-platform line endings
6. **Version and naming consistency** review (documentation corrections only)

---

## Licensing strategy

Orae Aevara is **not** released under an OSI-approved open-source license.

### Rationale

The project philosophy (Phase 21.3 brief):

- Public source code, documentation, and binaries for **transparency and verification**
- **All rights reserved** until architecture matures
- No permission for copy, fork, redistribute, modify, commercialize, or derivative works without written consent
- Future relicensing remains possible

### Files

| File | Role |
|------|------|
| [LICENSE](../LICENSE) | Authoritative repository license (new in 21.3) |
| [LICENSE.txt](../LICENSE.txt) | Distribution copy — referenced by Inno Setup and release builder |
| [ORAE_AEVARA_THIRD_PARTY_LICENSES.md](ORAE_AEVARA_THIRD_PARTY_LICENSES.md) | Third-party attribution audit |

Both LICENSE and LICENSE.txt carry identical Orae Aevara terms. Third-party components retain upstream licenses.

---

## README updates

[README.md](../README.md) was rewritten for public publication while preserving architectural truth from subsystem READMEs and Phase 20–21 documentation.

### Added

- Publication notice (source-available, all-rights-reserved)
- Product description, scientific focus, platform support table
- Repository philosophy table
- End-user and developer quick starts
- Release build instructions for maintainers
- Licensing summary and documentation index
- Naming conventions table
- Website placeholder section
- Version block (v1.0.1, `calendar_v1-1-1`)

### Preserved

- Core data-flow architecture (COSMOLOGY → CALENDAR → UI)
- Subsystem roles and directory purposes
- Links to existing deep documentation (`COSMOLOGY/README.md`, `CALENDAR/README.md`, phase reports)
- Certified artifact mode as the v1.0.1 runtime path

### Not changed

- Subsystem READMEs (COSMOLOGY, CALENDAR, AstroApp) — still authoritative for internal detail
- Phase 20–21 technical reports — historical record unchanged

---

## Third-party audit

Full report: [ORAE_AEVARA_THIRD_PARTY_LICENSES.md](ORAE_AEVARA_THIRD_PARTY_LICENSES.md)

| Category | Components audited | Dependency changes |
|----------|-------------------|-------------------|
| Embedded CPython 3.10.11 | PSF License | None |
| Python API runtime (19 packages) | MIT / BSD / PSF | None |
| Expo / React Native (build-time) | MIT (predominant) | None |
| ELP 2000-82B reference data | Scientific / CDS provenance | None |
| VSOP87 (embedded coefficients) | Astronomical theory citation | None |
| Dev-only (pytest, Node toolchain) | Documented, not shipped | None |

---

## GitHub preparation

### Repository hygiene

| Item | Before 21.3 | After 21.3 | Change |
|------|-------------|------------|--------|
| `.gitignore` | Present | Unchanged | Adequate for publication |
| `.gitattributes` | Absent | **Added** | Line ending + binary attributes |
| `LICENSE` | Absent | **Added** | Custom all-rights-reserved |
| `LICENSE.txt` | Generic notice | **Updated** | Aligned with LICENSE |
| `README.md` | Outdated (Oracle_LLM refs) | **Rewritten** | Publication-ready |
| Generated dirs ignored | `embedded_python/`, `dist/` | Unchanged | Correct |
| Release artifacts in repo | gitignored | Unchanged | Binaries via GitHub Releases only |

### `.gitattributes` rationale

Added to normalize line endings across Windows/macOS/Linux contributors and mark binary assets (`.png`, `.ico`, `.zip`, `.exe`) correctly for GitHub diffs. Shell scripts use LF; batch/ISS use CRLF.

---

## Naming conventions

Three forms appear intentionally across the codebase. **No folder renames** were performed in Phase 21.3.

| Form | Example locations | Intended use |
|------|-------------------|--------------|
| **Orae Aevara** | Installer strings, `runtime_manifest.json` product name, documentation titles, launcher output | Human-readable product name |
| **OraeAevara** | `OraeAevara.exe`, `OraeAevara_Portable.zip`, `dist/OraeAevara_v1.0.1/`, C# launcher | Identifiers without spaces — files, directories, executables |
| **Orae_Aevara** | `ORAE_AEVARA_*.md`, `.orae_aevara/` runtime state dir | Documentation and internal phase naming |
| **OraeAevara** (folder) | Repository root on disk | Current workspace path (renamed from `Oracle_LLM/`) |
| **oracle-llm** | `pyproject.toml` `name` field | Historical Poetry distribution id |
| **Oracle_LLM** | Comments in `DATA/paths.py`, legacy docs, Cursor project slug | Historical disk name — migrate references over time |
| **Aevara / Aevaran** | Engine lineage in architecture docs | Scientific/product lineage terms |

### Recommended future standard (Phase 22+)

1. **Product strings:** always `Orae Aevara`
2. **Filesystem identifiers:** always `OraeAevara` (no underscore, no space)
3. **Documentation filenames:** keep `ORAE_AEVARA_*` prefix for consistency with existing corpus
4. **Poetry package name:** rename `oracle-llm` → `orae-aevara` when packaging refactor is scheduled (not 21.3)
5. **Comment drift:** gradually replace `Oracle_LLM` path comments with `OraeAevara` in non-runtime files

---

## Version verification

| Source | Version | Consistent? | Action in 21.3 |
|--------|---------|-------------|----------------|
| `packaging/runtime_manifest.json` → `product.version` | `1.0.1` | ✓ | Updated `launcher.phase` → `21.3` (metadata only) |
| `packaging/windows/OraeAevara.iss` | `1.0.1` | ✓ | None |
| `docs/ORAE_AEVARA_v1_0_1_RELEASE.md` | v1.0.1 | ✓ | None |
| `LICENSE` / `LICENSE.txt` | v1.0.1 | ✓ | Updated text |
| `README.md` | v1.0.1 | ✓ | Updated |
| `scripts/build_orae_aevara_package.py` | `PRODUCT_VERSION = "1.0.1"` | ✓ | None (verified) |
| `pyproject.toml` → `version` | `0.1.0` | ⚠ Drift | **Documented** — dev package version; not product version |
| `AstroApp/package.json` → `version` | `1.0.0` | ⚠ Drift | **Documented** — Expo app semver; align in future UI release phase |
| `README_FIRST_RUN.md` | "v1" | ⚠ Drift | **Corrected** → v1.0.1 |

Product version **v1.0.1** is authoritative for releases. Poetry and Expo package versions are internal semver tracks.

---

## Modifications log

| File | Change type | Runtime impact |
|------|-------------|----------------|
| `LICENSE` | **Added** | None |
| `LICENSE.txt` | Updated legal text | None — distribution metadata |
| `README.md` | Rewritten for publication | None |
| `README_FIRST_RUN.md` | Path + version doc fixes | None |
| `.gitattributes` | **Added** | None |
| `packaging/runtime_manifest.json` | `launcher.phase` → `21.3` | None |
| `docs/ORAE_AEVARA_THIRD_PARTY_LICENSES.md` | **Added** | None |
| `docs/ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md` | **Added** | None |
| `docs/ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md` | **Added** (this file) | None |
| `docs/ORAE_AEVARA_REPOSITORY_STRUCTURE.md` | LICENSE reference update | None |

**No changes** to: `api/`, `CALENDAR/`, `COSMOLOGY/`, `AstroApp/src/`, launcher logic, artifact bundle, embedded runtime scripts, installer logic, or tests.

---

## Verification

Executed **2026-06-27** on Windows development host.

### Targeted pytest (publication-related)

Executed **2026-06-27** on Windows development host.

| Test module | Result |
|-------------|--------|
| `tests/test_orae_aevara_launcher.py` | **PASS** (1 test) |
| `tests/test_static_ui.py` | **PASS** (3 tests) |
| `tests/test_release_bundle.py` | **PASS** (1 test) |

**Total:** 5 passed, 0 failed.

- Embedded staging smoke: **PASS** (Phase 21.2)
- Launcher validate: **PASS** (Phase 21.2)
- Calendar certification artifact `calendar_v1-1-1`: **Unchanged**

### Stability assertions

| Area | Status |
|------|--------|
| Runtime behavior | **Unchanged** |
| Packaging scripts | **Unchanged** |
| Calendar certification | **Unchanged** |
| Cosmology engine | **Unchanged** |
| API contracts | **Unchanged** |
| Embedded runtime layout | **Unchanged** |
| Static frontend mount | **Unchanged** |

---

## Success criteria

| Criterion | Met |
|-----------|-----|
| Clearly defined licensing position (not OSI OSS) | ✓ |
| Professional README with publication notice | ✓ |
| Complete publication checklist | ✓ |
| Third-party attribution documented | ✓ |
| Consistent project identity documented | ✓ |
| Source-visible, transparency-first model preserved | ✓ |
| No runtime functionality changed | ✓ |

---

## Next steps (maintainer)

1. Complete unchecked items in [ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md](ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md)
2. Replace `PLACEHOLDER` GitHub URLs in README when remote is created
3. Build fresh release artifacts on Windows maintainer host
4. Create annotated tag `v1.0.1` and GitHub Release
5. Set repository description, topics, and visibility to public

---

## Related documents

- [ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md](ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md)
- [ORAE_AEVARA_THIRD_PARTY_LICENSES.md](ORAE_AEVARA_THIRD_PARTY_LICENSES.md)
- [ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md](ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md)
- [ORAE_AEVARA_v1_0_1_RELEASE.md](ORAE_AEVARA_v1_0_1_RELEASE.md)
- [ORAE_AEVARA_REPOSITORY_STRUCTURE.md](ORAE_AEVARA_REPOSITORY_STRUCTURE.md)
