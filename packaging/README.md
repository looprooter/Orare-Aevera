# packaging/

**Status:** Seed assets only — Installer Pipeline V2 has **not** begun.

Production builds end at the desktop artifact produced by:

[`docs/development/BUILD_GRAPH.md`](../docs/development/BUILD_GRAPH.md)

```
poetry run python scripts/build/build_project.py
→ dist/artifacts/desktop/tauri/OraeAevara.exe
```

## Retained for Installer V2

| Path | Purpose |
|------|---------|
| `windows/OraeAevara.ico` | Product icon seed for future Windows packaging |

## Retired V1 packaging

Legacy AppImage/Flatpak/macOS/launcher templates were moved to:

`_archive/installer_pipeline_v1/orphaned_live_packaging/`

Installer Pipeline V1 retirement: `_archive/installer_pipeline_v1/V1_RETIREMENT.md`

Do not restore V1 builders into this directory.
