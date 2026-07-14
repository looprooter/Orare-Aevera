"""REL mobile Android scaffolding — re-exports REL-3C capability gate."""

from __future__ import annotations

from releng.android.capability import (
    AndroidCapabilityError as MobilePlatformCapabilityError,
    require_android_application_package,
)

__all__ = [
    "MobilePlatformCapabilityError",
    "require_android_application_package",
]
