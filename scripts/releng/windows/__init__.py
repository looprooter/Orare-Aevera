"""Windows platform packaging (REL-2B)."""

from __future__ import annotations

from releng.windows.installer import (
    BUILDER_IDENTITY as INSTALLER_BUILDER_IDENTITY,
    WindowsInstallerError,
    build_windows_installer,
    find_iscc,
    package_filename as installer_package_filename,
)
from releng.windows.portable import (
    BUILDER_IDENTITY as PORTABLE_BUILDER_IDENTITY,
    WindowsPortableError,
    build_windows_portable,
    package_filename as portable_package_filename,
)

# Back-compat alias used by earlier REL-2B.1 imports.
BUILDER_IDENTITY = PORTABLE_BUILDER_IDENTITY

__all__ = [
    "BUILDER_IDENTITY",
    "INSTALLER_BUILDER_IDENTITY",
    "PORTABLE_BUILDER_IDENTITY",
    "WindowsInstallerError",
    "WindowsPortableError",
    "build_windows_installer",
    "build_windows_portable",
    "find_iscc",
    "installer_package_filename",
    "portable_package_filename",
]
