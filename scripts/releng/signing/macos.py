"""macOS Developer ID + notarization hooks (Phase F-D).

Production: codesign / notarytool via env-injected identity.
Development: unsigned or ORAE_SIGN_FIXTURE sidecar.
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


class MacOSDeveloperIdProvider:
    platform = SigningPlatform.MACOS

    def credentials(self) -> CredentialRef:
        return CredentialRef(
            kind="developer_id",
            env_vars=("ORAE_MACOS_SIGN_IDENTITY",),
            path_env=None,
            options={
                "notary_profile_env": "ORAE_MACOS_NOTARY_PROFILE",
                "staple": True,
            },
        )

    def is_configured(self) -> bool:
        if fixture_signing_enabled():
            return True
        return bool(os.environ.get("ORAE_MACOS_SIGN_IDENTITY", "").strip()) and bool(
            shutil.which("codesign")
        )

    def sign(self, request: SigningRequest) -> SigningResult:
        pkg = require_file(request.package_path, "macOS package")
        if fixture_signing_enabled() and not os.environ.get("ORAE_MACOS_SIGN_IDENTITY"):
            return write_fixture_signature(
                pkg, platform=self.platform, method="macos_fixture_codesign"
            )
        if not self.is_configured():
            return UnsignedDevelopmentProvider(self.platform).sign(request)

        identity = os.environ["ORAE_MACOS_SIGN_IDENTITY"].strip()
        codesign = shutil.which("codesign")
        if not codesign:
            raise SigningError("codesign not found")
        # Sign DMG or nested .app target. Fail closed on tooling error.
        completed = subprocess.run(
            [codesign, "--force", "--options", "runtime", "--sign", identity, str(pkg)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise SigningError(f"codesign failed:\n{completed.stderr}")

        evidence: dict = {
            "trust_tier": "production",
            "identity": identity,
            "codesign": True,
        }
        profile = os.environ.get("ORAE_MACOS_NOTARY_PROFILE", "").strip()
        notary = shutil.which("notarytool")
        if profile and notary:
            submit = subprocess.run(
                [
                    notary,
                    "submit",
                    str(pkg),
                    "--keychain-profile",
                    profile,
                    "--wait",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if submit.returncode != 0:
                raise SigningError(f"notarytool failed:\n{submit.stderr}")
            evidence["notarized"] = True
            stapler = shutil.which("stapler")
            if stapler:
                staple = subprocess.run(
                    [stapler, "staple", str(pkg)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if staple.returncode != 0:
                    raise SigningError(f"stapler failed:\n{staple.stderr}")
                evidence["stapled"] = True

        return SigningResult(
            signed=True,
            package_path=pkg,
            method="macos_codesign_notarize",
            detail="macOS codesign (+ optional notarization) applied",
            evidence=evidence,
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
            raise SigningError(f"codesign --verify failed:\n{completed.stderr}")
        return True


__all__ = ["MacOSDeveloperIdProvider"]
