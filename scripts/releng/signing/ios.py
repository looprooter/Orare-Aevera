"""iOS codesign / provisioning hooks (Phase F-F).

Certificates and provisioning profiles injected via env — never committed.
No App Store upload automation.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from releng.signing.interface import (
    CredentialRef,
    SigningError,
    SigningPlatform,
    SigningRequest,
    SigningResult,
    UnsignedDevelopmentProvider,
    fixture_signing_enabled,
    require_file,
    verify_fixture_signature,
    write_fixture_signature,
)


class IosCodesignProvider:
    platform = SigningPlatform.IOS

    def credentials(self) -> CredentialRef:
        return CredentialRef(
            kind="ios_codesign",
            env_vars=("ORAE_IOS_SIGN_IDENTITY",),
            path_env="ORAE_IOS_PROVISIONING_PROFILE",
            options={"entitlements_env": "ORAE_IOS_ENTITLEMENTS"},
        )

    def is_configured(self) -> bool:
        if fixture_signing_enabled():
            return True
        return bool(os.environ.get("ORAE_IOS_SIGN_IDENTITY", "").strip()) and bool(
            shutil.which("codesign")
        )

    def sign(self, request: SigningRequest) -> SigningResult:
        pkg = require_file(request.package_path, "iOS package")
        if fixture_signing_enabled() and not os.environ.get("ORAE_IOS_SIGN_IDENTITY"):
            return write_fixture_signature(
                pkg, platform=self.platform, method="ios_fixture_codesign"
            )
        if not self.is_configured():
            return UnsignedDevelopmentProvider(self.platform).sign(request)

        identity = os.environ["ORAE_IOS_SIGN_IDENTITY"].strip()
        codesign = shutil.which("codesign")
        if not codesign:
            raise SigningError("codesign not found")
        cmd = [codesign, "--force", "--sign", identity]
        entitlements = os.environ.get("ORAE_IOS_ENTITLEMENTS", "").strip()
        if entitlements:
            cmd.extend(["--entitlements", entitlements])
        cmd.append(str(pkg))
        completed = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise SigningError(f"iOS codesign failed:\n{completed.stderr}")
        return SigningResult(
            signed=True,
            package_path=pkg,
            method="ios_codesign",
            detail="iOS codesign applied",
            evidence={
                "trust_tier": "production",
                "identity": identity,
                "provisioning_profile": os.environ.get(
                    "ORAE_IOS_PROVISIONING_PROFILE", ""
                )
                or None,
            },
        )

    def verify(self, package_path: Path, *, signature_path: Path | None = None) -> bool:
        pkg = Path(package_path)
        if fixture_signing_enabled() or signature_path:
            return verify_fixture_signature(pkg, signature_path=signature_path)
        codesign = shutil.which("codesign")
        if not codesign:
            return False
        completed = subprocess.run(
            [codesign, "--verify", "--verbose", str(pkg)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise SigningError(f"iOS codesign verify failed:\n{completed.stderr}")
        return True


__all__ = ["IosCodesignProvider"]
