"""Linux platform packaging (REL-2C)."""

from __future__ import annotations

from releng.linux.appimage import (
    BUILDER_IDENTITY as APPIMAGE_BUILDER_IDENTITY,
    LinuxAppImageError,
    build_linux_appimage,
    find_appimagetool,
    package_filename as appimage_package_filename,
)
from releng.linux.capability import (
    PlatformCapabilityError,
    is_linux_runnable_binary,
    require_linux_desktop_shell,
)
from releng.linux.flatpak import (
    BUILDER_IDENTITY as FLATPAK_BUILDER_IDENTITY,
    LinuxFlatpakError,
    build_linux_flatpak,
    find_flatpak,
    find_flatpak_builder,
    package_filename as flatpak_package_filename,
)

# Default export remains AppImage (REL-2C.2 primary format).
BUILDER_IDENTITY = APPIMAGE_BUILDER_IDENTITY
package_filename = appimage_package_filename

__all__ = [
    "APPIMAGE_BUILDER_IDENTITY",
    "BUILDER_IDENTITY",
    "FLATPAK_BUILDER_IDENTITY",
    "LinuxAppImageError",
    "LinuxFlatpakError",
    "PlatformCapabilityError",
    "appimage_package_filename",
    "build_linux_appimage",
    "build_linux_flatpak",
    "find_appimagetool",
    "find_flatpak",
    "find_flatpak_builder",
    "flatpak_package_filename",
    "is_linux_runnable_binary",
    "package_filename",
    "require_linux_desktop_shell",
]
