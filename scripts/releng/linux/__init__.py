"""Linux platform packaging (REL-2C)."""

from __future__ import annotations

from releng.linux.appimage import (
    BUILDER_IDENTITY,
    LinuxAppImageError,
    PlatformCapabilityError,
    build_linux_appimage,
    find_appimagetool,
    package_filename,
    require_linux_desktop_shell,
)

__all__ = [
    "BUILDER_IDENTITY",
    "LinuxAppImageError",
    "PlatformCapabilityError",
    "build_linux_appimage",
    "find_appimagetool",
    "package_filename",
    "require_linux_desktop_shell",
]
