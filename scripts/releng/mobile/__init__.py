"""REL mobile packaging scaffolding (Phase C)."""

from __future__ import annotations

from releng.mobile.android import (
    MobilePlatformCapabilityError as AndroidCapabilityError,
    require_android_application_package,
)
from releng.mobile.ios import (
    MobilePlatformCapabilityError as IosCapabilityError,
    require_ios_application_package,
)

__all__ = [
    "AndroidCapabilityError",
    "IosCapabilityError",
    "require_android_application_package",
    "require_ios_application_package",
]
