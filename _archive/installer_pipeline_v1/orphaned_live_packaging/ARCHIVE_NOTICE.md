# Orphaned live packaging (REL-0B)

These templates lived under live `packaging/` after Installer Pipeline V1 retirement
but were **not** wired to `scripts/build/build_project.py`.

Relocated from the live tree during REL-0B so Installer V2 starts without ambiguity.

| Former live path | Contents |
|------------------|----------|
| `packaging/linux/` | AppImage + Flatpak templates |
| `packaging/macos/` | `build_macos.sh` |
| `packaging/launchers/` | Sealed-installer launchers |
| `packaging/README.md` | V1-era packaging narrative |

**Retained in live tree:** `packaging/windows/OraeAevara.ico` (V2 seed icon).

See: `_archive/installer_pipeline_v1/V1_RETIREMENT.md`
