"""Windows Authenticode signing hooks (Phase F-C).

Production: signtool via ORAE_WIN_SIGNTOOL / certificate refs.
Development: unsigned or ORAE_SIGN_FIXTURE sidecar.
Never embeds certificates or passwords.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from releng.common.hashing import sha256_file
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


class WindowsAuthenticodeProvider:
    platform = SigningPlatform.WINDOWS

    def credentials(self) -> CredentialRef:
        # Password is read only from ORAE_WIN_CERT_PASSWORD at sign time —
        # never stored on CredentialRef / never logged.
        return CredentialRef(
            kind="authenticode",
            env_vars=("ORAE_WIN_CERT_PASSWORD",),
            path_env="ORAE_WIN_CERT_PFX",
            options={
                "signtool_env": "ORAE_WIN_SIGNTOOL",
                "timestamp_url_env": "ORAE_WIN_TIMESTAMP_URL",
                "thumbprint_env": "ORAE_WIN_CERT_THUMBPRINT",
                "password_env": "ORAE_WIN_CERT_PASSWORD",
            },
        )

    def is_configured(self) -> bool:
        if fixture_signing_enabled():
            return True
        creds = self.credentials()
        tool = os.environ.get("ORAE_WIN_SIGNTOOL", "").strip() or shutil.which("signtool")
        if not tool:
            return False
        # PFX path + password, or certificate store thumbprint.
        if creds.resolved_path() is not None:
            return bool(os.environ.get("ORAE_WIN_CERT_PASSWORD", "").strip())
        return bool(os.environ.get("ORAE_WIN_CERT_THUMBPRINT", "").strip())

    def sign(self, request: SigningRequest) -> SigningResult:
        pkg = require_file(request.package_path, "Windows package")
        if fixture_signing_enabled() and not self._production_armed():
            return write_fixture_signature(
                pkg, platform=self.platform, method="windows_fixture_authenticode"
            )
        # Authenticode applies to PE/installers only — never ZIP (checksum-only).
        suffix = pkg.suffix.lower()
        if suffix not in {".exe", ".msi", ".dll", ".cab"}:
            return SigningResult(
                signed=False,
                package_path=pkg,
                method="authenticode_skipped_non_pe",
                detail=f"Authenticode not applicable to {suffix or 'extensionless'} (checksum-only)",
                evidence={"trust_tier": "checksum_only", "reason": "non_pe_package"},
            )
        if not self.is_configured():
            return UnsignedDevelopmentProvider(self.platform).sign(request)

        tool = os.environ.get("ORAE_WIN_SIGNTOOL", "").strip() or shutil.which("signtool")
        if not tool:
            raise SigningError("signtool not found (set ORAE_WIN_SIGNTOOL)")
        pfx = self.credentials().resolved_path()
        thumb = os.environ.get("ORAE_WIN_CERT_THUMBPRINT", "").strip()
        ts = os.environ.get("ORAE_WIN_TIMESTAMP_URL", "").strip() or (
            "http://timestamp.digicert.com"
        )
        cmd = [tool, "sign", "/fd", "SHA256", "/td", "SHA256", "/tr", ts]
        if pfx is not None:
            cmd.extend(["/f", str(pfx)])
            password = os.environ.get("ORAE_WIN_CERT_PASSWORD", "")
            if password:
                cmd.extend(["/p", password])
            else:
                raise SigningError(
                    "ORAE_WIN_CERT_PFX set but ORAE_WIN_CERT_PASSWORD is empty"
                )
        elif thumb:
            cmd.extend(["/sha1", thumb])
        else:
            raise SigningError("Windows signing armed without PFX or thumbprint")
        cmd.append(str(pkg))
        completed = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise SigningError(
                f"signtool failed ({completed.returncode}):\n{completed.stderr}"
            )
        return SigningResult(
            signed=True,
            package_path=pkg,
            method="authenticode_signtool",
            detail="Windows Authenticode signature applied",
            evidence={
                "trust_tier": "production",
                "tool": tool,
                "timestamp_url": ts,
                "package_sha256_after_sign": sha256_file(pkg),
            },
        )

    def verify(self, package_path: Path, *, signature_path: Path | None = None) -> bool:
        pkg = Path(package_path)
        if fixture_signing_enabled() or signature_path:
            return verify_fixture_signature(pkg, signature_path=signature_path)
        tool = os.environ.get("ORAE_WIN_SIGNTOOL", "").strip() or shutil.which("signtool")
        if not tool:
            return False
        completed = subprocess.run(
            [tool, "verify", "/pa", str(pkg)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise SigningError(f"signtool verify failed:\n{completed.stderr}")
        return True

    def _production_armed(self) -> bool:
        pfx = os.environ.get("ORAE_WIN_CERT_PFX", "").strip()
        thumb = os.environ.get("ORAE_WIN_CERT_THUMBPRINT", "").strip()
        if thumb:
            return True
        if pfx:
            return bool(os.environ.get("ORAE_WIN_CERT_PASSWORD", "").strip())
        return False


__all__ = ["WindowsAuthenticodeProvider"]
