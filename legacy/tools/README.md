# Legacy tools (historical)

Obsolete build and verification scripts from the FastAPI / embedded-Python era (Phases 20–23).
Preserved for historical reference — **not part of the active release pipeline**.

| Directory | Contents |
| --- | --- |
| `packaging/` | Embedded Python builder, deprecated AppImage wrapper |
| `verification/` | FastAPI package smoke tests, portable ZIP verifier |
| `migration/` | Reserved for future archival of one-off migration scripts |

Active equivalents:

- Build: `scripts/build_release_all.py`, `scripts/build_tauri_release.py`
- Verify: `scripts/verify_release_offline_seal.py`, `scripts/ci_release_gate.py`
- Release library: `release/`
