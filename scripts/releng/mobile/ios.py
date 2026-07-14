"""REL mobile iOS scaffolding — re-exports REL-3D capability gate."""

from __future__ import annotations

from releng.ios.capability import (
    IosCapabilityError as MobilePlatformCapabilityError,
    require_ios_application_package,
)

__all__ = [
    "MobilePlatformCapabilityError",
    "require_ios_application_package",
]
