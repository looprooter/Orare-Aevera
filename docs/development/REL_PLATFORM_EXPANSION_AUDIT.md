# REL Platform Expansion Audit

| Field | Value |
|-------|-------|
| **Program** | REL Platform Expansion |
| **Phase** | Phase 0 — Audit Before Coding |
| **Date** | 2026-07-13 |
| **Status** | Complete |
| **Prerequisites** | Phase A–C · Phase E · REL-2A–2C |

---

## 0. Verdict

Phase E made the **producer + snapshot contract** multi-platform-ready. REL packaging is **complete only for Windows + Linux**. macOS / Android / iOS need REL consumers of the same law — not a new architecture.

```text
BUILD_GRAPH produces certified platform artifacts.
REL consumes them and wraps them into distribution formats.
```

**Nomenclature:** This program uses **REL-3A … REL-3F** as the post–Phase E expansion wave. Constitutional REL-2D/E/F (macOS/Android/iOS builders) and REL-3 aggregation remain the long-term IDs; 3A–3F here are execution gates, not a second constitution.

---

## 1. Findings

### Already generalize correctly

| Module | Notes |
|--------|-------|
| `releng.common.snapshot` | Nested `platform_artifacts`, resolvers, legacy Windows bridge |
| `releng.common.platform_capability` | `can_package` / `packaging_capabilities` |
| `releng.common.{paths,hashing,manifests,lifecycle,validation}` | Platform-agnostic foundation |
| `releng.linux.capability` | Gold-standard Capability Gate (no Windows fallback) |
| `releng.mobile.{android,ios}` | Capability scaffolding only |
| Snapshotter `_collect_platform_artifacts` | Pins all five platforms when present |

### Still Windows/Linux-biased

| Issue | Detail |
|-------|--------|
| Shared staging lives in `windows.portable` | Linux AppImage/Flatpak import it |
| Flat `desktop_shell` still written | Windows-only compatibility mirror |
| No `releng/macos/` packaging | Missing |
| Android/iOS CLIs are BUILD_GRAPH registrars | `build_android_release.py` / `build_ios_release.py` ≠ REL packagers |
| Single `package_manifest.json` per platform | Portable vs installer / AppImage vs Flatpak can clobber |

### Phase E readiness for REL migration

| Layer | Ready? |
|-------|--------|
| Snapshot nested roles | Yes |
| Host capability matrix | Yes |
| Packaging capability query | Yes |
| Windows / Linux REL packages | Yes |
| macOS / Android / iOS REL packages | No |

---

## 2. Required changes

1. **REL-3A** — Artifact Capability Gate helpers + extract desktop staging out of Windows module (not into `common` dumping ground).
2. **REL-3B** — `releng/macos/` + `build_macos_release.py` → DMG (unsigned).
3. **REL-3C** — `releng/android/` packaging + dedicated package CLI (do not overwrite BUILD_GRAPH register CLIs).
4. **REL-3D** — `releng/ios/` packaging + dedicated package CLI.
5. **REL-3E** — Unified multi-platform validation matrix tests.
6. **REL-3F** — Signing **hooks only** (no credentials).

---

## 3. Forbidden changes

- Call `build_project.py` from REL
- Mutate Runtime Bundle / Calendar / COSMOLOGY / UAEC
- Invent platform artifacts
- Cross-platform artifact fallback
- Dump ISCC / appimagetool / hdiutil / Gradle / Xcode into `releng.common`
- Implement production signing, notarization, or store upload
- Claim Phase E completed REL packaging for all platforms

---

## 4. Migration risks

| Risk | Mitigation |
|------|------------|
| CLI name collision (Android/iOS) | Keep BUILD_GRAPH registrars; add `package_*_release.py` for REL |
| Staging owned by Windows | Extract `releng.desktop.staging` |
| Manifest clobber | Prefer format-aware evidence when practical; document known limitation |
| Premature aggregation | No `release_manifest.json` aggregation in this wave |
| Over-generalizing `common` | Thin gates only; wrap stays in platform modules |

---

## 5. Recommended execution order

```text
REL-3A foundation
  → REL-3B macOS
  → REL-3C Android
  → REL-3D iOS
  → REL-3E unified validation
  → REL-3F signing hooks only
```

Then later (out of scope here): native CI compile matrix, credentials, store delivery, Phase F certification.

---

## 6. Abstraction discipline

`releng.common` remains:

- paths · hashing · snapshot read · lifecycle · manifests · validation · thin capability query

Platform modules own:

- format validation · tooling · staging variants · package emit

If desktop sharing is needed, use **`releng.desktop`**, not more `common`.
