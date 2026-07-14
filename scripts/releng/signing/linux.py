"""Linux package trust (Phase F-G) — GPG / checksum signatures.

AppImage: optional GPG detached signature.
Flatpak: repository signing metadata hooks.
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


class LinuxTrustProvider:
    platform = SigningPlatform.LINUX

    def credentials(self) -> CredentialRef:
        return CredentialRef(
            kind="gpg",
            env_vars=(),
            path_env="ORAE_LINUX_GPG_KEY",
            options={"key_id_env": "ORAE_LINUX_GPG_KEY_ID"},
        )

    def is_configured(self) -> bool:
        if fixture_signing_enabled():
            return True
        return bool(
            os.environ.get("ORAE_LINUX_GPG_KEY_ID", "").strip()
            and shutil.which("gpg")
        )

    def sign(self, request: SigningRequest) -> SigningResult:
        pkg = require_file(request.package_path, "Linux package")
        if fixture_signing_enabled() and not os.environ.get("ORAE_LINUX_GPG_KEY_ID"):
            return write_fixture_signature(
                pkg, platform=self.platform, method="linux_fixture_gpg"
            )
        if not self.is_configured():
            return UnsignedDevelopmentProvider(self.platform).sign(request)

        key_id = os.environ["ORAE_LINUX_GPG_KEY_ID"].strip()
        gpg = shutil.which("gpg")
        if not gpg:
            raise SigningError("gpg not found")
        sig_path = Path(str(pkg) + ".asc")
        completed = subprocess.run(
            [gpg, "--batch", "--yes", "--detach-sign", "--armor", "-u", key_id, "-o", str(sig_path), str(pkg)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise SigningError(f"gpg sign failed:\n{completed.stderr}")
        return SigningResult(
            signed=True,
            package_path=pkg,
            method="linux_gpg_detached",
            detail=f"GPG detached signature: {sig_path.name}",
            evidence={"trust_tier": "production", "key_id": key_id},
            signature_path=sig_path,
        )

    def verify(self, package_path: Path, *, signature_path: Path | None = None) -> bool:
        pkg = Path(package_path)
        if fixture_signing_enabled() or (
            signature_path and str(signature_path).endswith(".orae-sig.json")
        ):
            return verify_fixture_signature(pkg, signature_path=signature_path)
        gpg = shutil.which("gpg")
        if not gpg:
            return False
        sig = Path(signature_path) if signature_path else Path(str(pkg) + ".asc")
        if not sig.is_file():
            return False
        completed = subprocess.run(
            [gpg, "--verify", str(sig), str(pkg)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise SigningError(f"gpg --verify failed:\n{completed.stderr}")
        return True


__all__ = ["LinuxTrustProvider"]
