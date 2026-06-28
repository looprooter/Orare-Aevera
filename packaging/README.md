# Packaging (active)

Active packaging assets for Orae Aevara v1.0.1 sealed releases.

## Release manifests

Production release metadata is generated exclusively by:

- `release/manifest_builder.py` → `dist/release_manifest.json`
- Staged into installers via `release/installer_assets.py`

The Phase 20–21 FastAPI-era manifest was archived to:

- `legacy/packaging/runtime_manifest.json`

Do not treat any file under `packaging/` as an authoritative release manifest.

## Linux AppImage

Canonical build path:

```
scripts/build_linux_release.py
  → scripts/build_linux_appimage.py
  → packaging/build/build_linux_appimage.sh   (optional shell wrapper)
```

## Windows

- Inno Setup: `packaging/windows/`
- Build orchestration: `scripts/build_windows_installer.py`

## Launcher templates (sealed installers)

Canonical `.bat` / `.sh` entrypoints copied into install bundles:

- `packaging/launchers/` — `OraeAevara.bat`, `OraeAevara.sh`, stop scripts, release smoke launcher
- Staging: `scripts/packaged_launchers.py` (used by `build_orae_aevara_package.py` and `linux_package_common.py`)

Developer wrappers live under `scripts/launchers/` (see `docs/REPOSITORY_CONSTITUTION.md` §10).
