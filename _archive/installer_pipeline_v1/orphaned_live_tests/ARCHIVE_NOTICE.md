# Orphaned installer-era tests (REL-0B)

Tests that validated Installer Pipeline V1 builders, seals, or live packaging paths.

They no longer validate an active installer pipeline.

| Former path | Note |
|-------------|------|
| `tests/release/test_installer_c7.py` | Installer artifact naming / assets |
| `tests/release/test_phase26d1_installer_seal.py` | V1 seal scripts / launchers |
| `tests/release/test_canonical_install.py` | Canonical install root / install manifest |
| `tests/release/test_phase26d2_offline_seal.py` | Offline seal of staged release trees |
| `tests/windows/windows_installer_validation_vectors.json` | Windows installer protocol vectors |
| `AstroApp/tests/test_phase_10_9g_installer_binding.ts` | Named installer-binding; lock-binding check |

Production release/artifact tests remain under `tests/release/` (lock, frontend purity, phase 27 contracts, etc.).
