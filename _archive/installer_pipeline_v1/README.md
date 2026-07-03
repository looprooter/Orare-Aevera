# Installer Pipeline V1 — Archived Reference

**Status:** RETIRED (Phase CLEAN-14)

This directory contains the complete Installer Pipeline V1 implementation, frozen for historical reference.

## Documentation

- [V1_RETIREMENT.md](V1_RETIREMENT.md) — why V1 was retired and what V2 will own

## Contents

| Subdirectory | Contents |
|--------------|----------|
| `scripts/` | V1 orchestration (build_windows_installer, package assembly, validation) |
| `release/` | V1 certification modules (FPR, runtime identity, provenance gate, sealing) |
| `packaging/windows/` | Inno Setup spec + C# launcher |

## Active production build (post CLEAN-14)

```
scripts/build_wasm_engine.py
scripts/stage_mobile_wasm.py
scripts/build_static_frontend.py
scripts/build_tauri_release.py
```

## Invoking archived code

Run scripts from this archive directly for forensic reference only:

```bash
python _archive/installer_pipeline_v1/scripts/build_windows_installer.py
```

Production stubs at original paths raise `InstallerPipelineV1RetiredError`.

**Do not restore V1 to production authority.** Installer Pipeline V2 is the successor.
