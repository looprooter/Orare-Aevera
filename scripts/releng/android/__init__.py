"""Android REL packaging (REL-3C)."""

from __future__ import annotations

from releng.android.apk import (
    AndroidCapabilityError,
    AndroidPackageError,
    aab_filename,
    apk_filename,
    build_android_aab,
    build_android_apk,
    require_android_application_package,
)

__all__ = [
    "AndroidCapabilityError",
    "AndroidPackageError",
    "aab_filename",
    "apk_filename",
    "build_android_aab",
    "build_android_apk",
    "require_android_application_package",
]
