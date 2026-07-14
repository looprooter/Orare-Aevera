"""Android keystore signing hooks (Phase F-E).

Keystore never enters BUILD_GRAPH. REL signs packages only.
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


class AndroidKeystoreProvider:
    platform = SigningPlatform.ANDROID

    def credentials(self) -> CredentialRef:
        return CredentialRef(
            kind="android_keystore",
            env_vars=("ORAE_ANDROID_KEY_ALIAS",),
            path_env="ORAE_ANDROID_KEYSTORE",
            options={
                "store_pass_env": "ORAE_ANDROID_KEYSTORE_PASSWORD",
                "key_pass_env": "ORAE_ANDROID_KEY_PASSWORD",
            },
        )

    def is_configured(self) -> bool:
        if fixture_signing_enabled():
            return True
        creds = self.credentials()
        return bool(creds.resolved_path() and creds.has_env())

    def sign(self, request: SigningRequest) -> SigningResult:
        pkg = require_file(request.package_path, "Android package")
        if fixture_signing_enabled() and not self.credentials().resolved_path():
            return write_fixture_signature(
                pkg, platform=self.platform, method="android_fixture_apksigner"
            )
        if not self.is_configured():
            return UnsignedDevelopmentProvider(self.platform).sign(request)

        keystore = self.credentials().resolved_path()
        assert keystore is not None
        alias = os.environ["ORAE_ANDROID_KEY_ALIAS"].strip()
        store_pass = os.environ.get("ORAE_ANDROID_KEYSTORE_PASSWORD", "")
        key_pass = os.environ.get("ORAE_ANDROID_KEY_PASSWORD", store_pass)
        apksigner = os.environ.get("ORAE_ANDROID_APKSIGNER", "").strip() or shutil.which(
            "apksigner"
        )
        if not apksigner:
            raise SigningError("apksigner not found (set ORAE_ANDROID_APKSIGNER)")
        out = pkg.with_name(pkg.stem + "-signed" + pkg.suffix)
        completed = subprocess.run(
            [
                apksigner,
                "sign",
                "--ks",
                str(keystore),
                "--ks-key-alias",
                alias,
                "--ks-pass",
                f"pass:{store_pass}",
                "--key-pass",
                f"pass:{key_pass}",
                "--out",
                str(out),
                str(pkg),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise SigningError(f"apksigner failed:\n{completed.stderr}")
        return SigningResult(
            signed=True,
            package_path=out if out.is_file() else pkg,
            method="android_apksigner",
            detail="Android APK/AAB signed via apksigner",
            evidence={"trust_tier": "production", "alias": alias},
        )

    def verify(self, package_path: Path, *, signature_path: Path | None = None) -> bool:
        pkg = Path(package_path)
        if fixture_signing_enabled() or signature_path:
            return verify_fixture_signature(pkg, signature_path=signature_path)
        apksigner = os.environ.get("ORAE_ANDROID_APKSIGNER", "").strip() or shutil.which(
            "apksigner"
        )
        if not apksigner:
            return False
        completed = subprocess.run(
            [apksigner, "verify", str(pkg)],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise SigningError(f"apksigner verify failed:\n{completed.stderr}")
        return True


__all__ = ["AndroidKeystoreProvider"]
