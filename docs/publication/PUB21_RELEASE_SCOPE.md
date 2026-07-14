# PUB-2.1 — Release Scope Profiles

**Date:** 2026-07-14  
**Publisher:** Rootlooper · **Author:** Owen Archaea

## Goal

Targeted releases validate **science + in-scope platforms only**.

A Windows-only GitHub release must not fail because Android (or other) platform artifacts changed after the snapshot.

## Confirmation

**Windows-only PUB-2 finalization can proceed without requiring unrelated platform artifacts to match.**

Science authority remains fail-closed for Runtime Bundle, Calendar, COSMOLOGY, and UAEC.

## Scopes

| Scope | Platforms | Packages |
|-------|-----------|----------|
| `windows-only` | windows | windows-installer, windows-portable |
| `android-only` | android | android-apk, android-aab |
| `ios-only` | ios | ios-ipa |
| `linux-only` | linux | linux-appimage, linux-flatpak |
| `macos-only` | macos | macos-dmg |
| `all-platforms` | all | *(full Artifact Gate — default for general tooling)* |

## Validation changes

`load_snapshot(..., release_scope=…)` always verifies science digests.

Platform Artifact Gate entries are verified **only** when their platform is in scope.

Default without scope remains `all-platforms` (conservative).

## Evidence format

```json
{
  "release_scope": "windows-only",
  "validated_platforms": ["windows"],
  "excluded_platforms": ["android", "ios", "linux", "macos"],
  "scoped_packages": ["windows-installer", "windows-portable"]
}
```

Also recorded on `release_candidate.json` under `release_scope`.

## Windows finalizer

```powershell
poetry run python scripts/build/pub2_finalize_windows_release.py `
  --snapshot-id <id> `
  --release-scope windows-only `
  --force
```

Default `--release-scope` is `windows-only`.

GitHub payload under `dist/github_release/OraeAevara-1.0.1/` contains only:

- `uploads/` (installer + portable)
- `SHA256SUMS`
- `RELEASE_NOTES.md`
- `bundle_manifest.json`
