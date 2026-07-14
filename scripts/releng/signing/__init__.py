"""Phase F signing layer — REL-only trust certification.

BUILD_GRAPH never touches keys. Credentials are external env/path refs.
Unsigned development mode remains the default without credentials.
"""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from releng.signing.android import AndroidKeystoreProvider
from releng.signing.interface import (
    CredentialRef,
    SigningError,
    SigningPlatform,
    SigningProvider,
    SigningRequest,
    SigningResult,
    UnsignedDevelopmentProvider,
    fixture_signing_enabled,
    signature_sidecar_path,
    verify_fixture_signature,
    write_fixture_signature,
)
from releng.signing.ios import IosCodesignProvider
from releng.signing.linux import LinuxTrustProvider
from releng.signing.macos import MacOSDeveloperIdProvider
from releng.signing.windows import WindowsAuthenticodeProvider

# Backward-compatible aliases from REL-3F
WindowsAuthenticodeHook = WindowsAuthenticodeProvider
LinuxChecksumHook = LinuxTrustProvider
MacOSDeveloperIdHook = MacOSDeveloperIdProvider
AndroidKeystoreHook = AndroidKeystoreProvider
IosProvisioningHook = IosCodesignProvider

_DEFAULT_PROVIDERS: dict[SigningPlatform, SigningProvider] = {
    SigningPlatform.WINDOWS: WindowsAuthenticodeProvider(),
    SigningPlatform.LINUX: LinuxTrustProvider(),
    SigningPlatform.MACOS: MacOSDeveloperIdProvider(),
    SigningPlatform.ANDROID: AndroidKeystoreProvider(),
    SigningPlatform.IOS: IosCodesignProvider(),
}


def get_signing_provider(platform: str | SigningPlatform) -> SigningProvider:
    if isinstance(platform, str):
        platform = SigningPlatform(platform.strip().lower())
    return _DEFAULT_PROVIDERS[platform]


def sign_package(
    platform: str | SigningPlatform,
    package_path: Path,
    *,
    product_version: str,
    snapshot_id: str,
    options: Mapping[str, object] | None = None,
    provider: SigningProvider | None = None,
    require_signed: bool = False,
) -> SigningResult:
    """
    Sign a REL package for the given platform.

    Default without credentials: unsigned development.
    With ORAE_SIGN_FIXTURE=1: detached fixture signature (tests/CI rehearsal).
    With production env: platform tooling (fail closed).
    """
    resolved = provider if provider is not None else get_signing_provider(platform)
    if isinstance(platform, str):
        plat = SigningPlatform(platform.strip().lower())
    else:
        plat = platform
    request = SigningRequest(
        platform=plat,
        package_path=Path(package_path),
        product_version=product_version,
        snapshot_id=snapshot_id,
        options=dict(options or {}),
    )
    if not resolved.is_configured():
        result = UnsignedDevelopmentProvider(plat).sign(request)
        if require_signed:
            raise SigningError(
                f"Signing required for {plat.value} but provider is not configured"
            )
        return result
    return resolved.sign(request)


def verify_package(
    platform: str | SigningPlatform,
    package_path: Path,
    *,
    signature_path: Path | None = None,
    provider: SigningProvider | None = None,
    require_signed: bool = False,
) -> bool:
    """Verify package signature. Fail closed on tamper when signed."""
    resolved = provider if provider is not None else get_signing_provider(platform)
    ok = resolved.verify(Path(package_path), signature_path=signature_path)
    if require_signed and not ok:
        raise SigningError(
            f"Signature required but missing/invalid for {package_path}"
        )
    return ok


# REL-3F alias
def prepare_signing(
    platform: str | SigningPlatform,
    package_path: Path,
    *,
    product_version: str,
    snapshot_id: str,
    options: Mapping[str, object] | None = None,
    provider: SigningProvider | None = None,
) -> SigningResult:
    return sign_package(
        platform,
        package_path,
        product_version=product_version,
        snapshot_id=snapshot_id,
        options=options,
        provider=provider,
        require_signed=False,
    )


__all__ = [
    "AndroidKeystoreHook",
    "AndroidKeystoreProvider",
    "CredentialRef",
    "IosCodesignProvider",
    "IosProvisioningHook",
    "LinuxChecksumHook",
    "LinuxTrustProvider",
    "MacOSDeveloperIdHook",
    "MacOSDeveloperIdProvider",
    "SigningError",
    "SigningPlatform",
    "SigningProvider",
    "SigningRequest",
    "SigningResult",
    "UnsignedDevelopmentProvider",
    "WindowsAuthenticodeHook",
    "WindowsAuthenticodeProvider",
    "fixture_signing_enabled",
    "get_signing_provider",
    "prepare_signing",
    "sign_package",
    "signature_sidecar_path",
    "verify_fixture_signature",
    "verify_package",
    "write_fixture_signature",
]
