# Orae Aevara — Repository Map

**Phase CLEAN-18** · Read this first. For detail see `docs/architecture/PROJECT_TOPOLOGY.md`.

| Path | Purpose |
|------|---------|
| `AstroApp/` | UI source (Expo / React / TypeScript) |
| `CALENDAR/` | Temporal mathematics (protected) |
| `COSMOLOGY/` | Astronomical engine (protected) |
| `wasm/` | Rust WASM compiler crate |
| `engine/` | Python runtime interface (Contract v1) |
| `tauri/` | Desktop shell (Tauri) |
| `scripts/build/` | Production build entrypoints |
| `scripts/audit/` | Forensics and CLEAN-phase tooling |
| `scripts/dev/` | Developer convenience utilities |
| `buildlib/` | Shared Python build utilities |
| `release/` | Compatibility shims → `buildlib/` |
| `contract/` | Frozen contracts and locks |
| `dist/` | Generated artifacts only (gitignored) |
| `_archive/` | Historical systems and retired tooling |
| `docs/` | Documentation (`architecture/`, `development/`, …) |

## dist/ layout

```
dist/
  artifacts/     build outputs (authoritative)
    wasm/
    frontend/
    desktop/
  packages/        finished distributables (V2)
    installer/
    portable/
  ci/
    current/       active reports
    archive/       reserved
  archive/         reserved
```

**Build:** `python scripts/build_project.py` → see `docs/development/BUILD_GRAPH.md`.
