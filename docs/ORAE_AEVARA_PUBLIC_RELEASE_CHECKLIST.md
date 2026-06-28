# Orae Aevara — Public Release Checklist

**Phase:** 21.3  
**Product version:** v1.0.1  
**Date:** 2026-06-27  
**Purpose:** Pre-flight checklist before making the GitHub repository public and publishing the first release

Use this document as a gate before `git push` to a public remote and before creating GitHub Release `v1.0.1`.

---

## Repository

| Item | Status | Notes |
|------|--------|-------|
| **README.md** | ✓ Ready | Publication notice, licensing summary, build/run instructions — Phase 21.3 |
| **LICENSE** | ✓ Ready | Source-available, all-rights-reserved — not OSI open source |
| **LICENSE.txt** | ✓ Ready | Mirrored for installer / release bundle (Inno Setup `LicenseFile`) |
| **Release notes** | ✓ Ready | [ORAE_AEVARA_v1_0_1_RELEASE.md](ORAE_AEVARA_v1_0_1_RELEASE.md) |
| **Third-party attribution** | ✓ Ready | [ORAE_AEVARA_THIRD_PARTY_LICENSES.md](ORAE_AEVARA_THIRD_PARTY_LICENSES.md) |
| **Documentation index** | ✓ Ready | README links to architecture, packaging, and phase docs |
| **Screenshots** | ☐ Placeholder | Add Observatory / Calendar screenshots to README or `docs/assets/` before marketing push |
| **README_FIRST_RUN.md** | ✓ Present | End-user troubleshooting guide |
| **.gitignore** | ✓ Verified | Ignores `embedded_python/`, `dist/`, embed zip, root scratch |
| **.gitattributes** | ✓ Added | Line ending normalization (Phase 21.3) |
| **No secrets in tree** | ☐ Verify | Scan for `.env`, API keys, credentials before public push |
| **No nested `.git`** | ✓ Resolved | Phase 21.2 removed `AstroApp/.git` |

---

## Code

| Item | Status | Notes |
|------|--------|-------|
| **Builds (source)** | ☐ Run on maintainer host | `poetry install --with api` |
| **Builds (embedded)** | ☐ Run on Windows host | `packaging/build/build_embedded_python.bat` |
| **Builds (static UI)** | ☐ Verify present | `frontend/dist/index.html` + observatory + calendar pages |
| **Builds (package)** | ☐ Run on Windows host | `packaging/build/build_orae_aevara_package.bat` |
| **Builds (release)** | ☐ Run on Windows host | `packaging/build/build_orae_aevara_release.bat` |
| **Tests — launcher** | ☐ Run | `poetry run pytest tests/test_orae_aevara_launcher.py -q` |
| **Tests — static UI** | ☐ Run | `poetry run pytest tests/test_static_ui.py -q` |
| **Tests — release bundle** | ☐ Run | `poetry run pytest tests/test_release_bundle.py -q` |
| **Tests — embedded smoke** | ☐ Run | `poetry run python scripts/verify_embedded_runtime.py dist/OraeAevara_staging` |
| **Package verification** | ☐ Run | `poetry run python scripts/verify_portable_release.py` (when ZIP built) |
| **Calendar certification** | ✓ Unchanged | Active artifact `calendar_v1-1-1`; no logic changes in 21.3 |
| **Runtime behavior** | ✓ Unchanged | Phase 21.3 is documentation and legal only |

---

## Distribution (v1.0.1)

| Item | Status | Notes |
|------|--------|-------|
| **Windows Portable** | ☐ Build | `dist/OraeAevara_v1.0.1/OraeAevara_Portable.zip` |
| **Windows Installer** | ☐ Build | `OraeAevara_Setup.exe` via Inno Setup 6 |
| **SHA256 checksums** | ☐ Generate | Produced by release builder into release directory |
| **Version — manifest** | ✓ `1.0.1` | `packaging/runtime_manifest.json` |
| **Version — installer** | ✓ `1.0.1` | `packaging/windows/OraeAevara.iss` |
| **Version — release notes** | ✓ v1.0.1 | `docs/ORAE_AEVARA_v1_0_1_RELEASE.md` |
| **LICENSE.txt in bundle** | ✓ Automated | `scripts/build_orae_aevara_release.py` |
| **Code signing** | ☐ Optional | Not required for v1.0.1; see [ORAE_AEVARA_CODE_SIGNING.md](ORAE_AEVARA_CODE_SIGNING.md) |

---

## GitHub

| Item | Status | Notes |
|------|--------|-------|
| **Repository visibility** | ☐ Set public | After checklist complete |
| **Repository description** | ☐ Set | Suggested: *Deterministic Aevaran Observatory and Calendar — source-available v1.0.1* |
| **Topics** | ☐ Add | Suggested: `astronomy`, `calendar`, `ephemeris`, `fastapi`, `expo`, `windows` |
| **Default branch** | ☐ Confirm | `master` or `main` — document choice |
| **Release tag** | ☐ Create | `v1.0.1` annotated tag matching product version |
| **GitHub Release** | ☐ Publish | Attach portable ZIP, installer, SHA256SUMS, release notes |
| **Branch protection** | ☐ Document | Recommendations below — configure in GitHub settings |
| **Issue templates** | ☐ Optional | Future phase |
| **SECURITY.md** | ☐ Optional | Future phase |

### Branch protection recommendations (documentation only)

For the default branch after public launch:

1. **Require pull request reviews** before merge (1 reviewer minimum when collaborators exist)
2. **Require status checks** — CI pytest + packaging smoke when CI is added
3. **Restrict force pushes** to default branch
4. **Do not** allow deletion of default branch
5. **Signed commits** — optional; not required for v1.0.1 solo maintainer workflow

---

## Website

| Item | Status | Notes |
|------|--------|-------|
| **Dedicated domain** | ☐ Future | Placeholder — TBD |
| **GitHub Pages** | ☐ Future | Candidate for documentation mirror |
| **Cloudflare Pages** | ☐ Future | Candidate for static docs + download redirect |
| **Release downloads** | ✓ GitHub Releases | Primary distribution channel for v1.0.1 |

---

## Legal and licensing

| Item | Status | Notes |
|------|--------|-------|
| **Custom LICENSE (not OSI)** | ✓ | [LICENSE](../LICENSE) |
| **Third-party audit** | ✓ | [ORAE_AEVARA_THIRD_PARTY_LICENSES.md](ORAE_AEVARA_THIRD_PARTY_LICENSES.md) |
| **Publication notice in README** | ✓ | Source-available, all-rights-reserved |
| **No accidental OSS license** | ☐ Verify | Ensure no `MIT`/`Apache`/`GPL` file replaces root LICENSE |

---

## Pre-push command summary

```bash
# From repository root (OraeAevara)

# 1. Targeted verification (Phase 21.3)
poetry run pytest tests/test_orae_aevara_launcher.py tests/test_static_ui.py tests/test_release_bundle.py -q

# 2. Optional full suite (expect live-mode failures under artifact default)
poetry run pytest tests -q

# 3. Launcher validate (dev tree)
poetry run python scripts/orae_aevara_launcher.py validate

# 4. Windows release build (maintainer host)
# packaging\build\build_orae_aevara_release.bat
```

---

## Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Maintainer | | | |
| Legal review (if applicable) | | | |

---

## Related documents

- [ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md](ORAE_AEVARA_PHASE21_3_PUBLICATION_AND_LICENSING.md)
- [ORAE_AEVARA_v1_0_1_RELEASE.md](ORAE_AEVARA_v1_0_1_RELEASE.md)
- [ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md](ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md)
