"""Phase F signing interface (REL owns signing — never BUILD_GRAPH).

Credentials are external references (env / paths). Never commit secrets.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Protocol

from releng.common.hashing import sha256_file


class SigningError(Exception):
    """Fail-closed signing / verification error."""


class SigningPlatform(str, Enum):
    WINDOWS = "windows"
    LINUX = "linux"
    MACOS = "macos"
    ANDROID = "android"
    IOS = "ios"


@dataclass(frozen=True)
class CredentialRef:
    """External credential pointers — never secret material itself."""

    kind: str
    env_vars: tuple[str, ...] = ()
    path_env: str | None = None
    options: Mapping[str, Any] = field(default_factory=dict)

    def resolved_path(self) -> Path | None:
        if not self.path_env:
            return None
        raw = os.environ.get(self.path_env, "").strip()
        return Path(raw) if raw else None

    def has_env(self) -> bool:
        return all(os.environ.get(name, "").strip() for name in self.env_vars)


@dataclass(frozen=True)
class SigningRequest:
    """Intent to sign a distribution package. Never carries secrets."""

    platform: SigningPlatform
    package_path: Path
    product_version: str
    snapshot_id: str
    options: Mapping[str, Any] = field(default_factory=dict)
    credentials: CredentialRef | None = None


@dataclass(frozen=True)
class SigningResult:
    """Outcome of a signing attempt (or explicit skip)."""

    signed: bool
    package_path: Path
    method: str
    detail: str
    evidence: Mapping[str, Any] = field(default_factory=dict)
    signature_path: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "signed": self.signed,
            "package_path": str(self.package_path),
            "method": self.method,
            "detail": self.detail,
            "evidence": dict(self.evidence),
            "signature_path": str(self.signature_path) if self.signature_path else None,
            "package_sha256": (
                sha256_file(self.package_path) if self.package_path.is_file() else None
            ),
        }


class SigningProvider(Protocol):
    """Platform signing provider. Implementations must not embed credentials."""

    platform: SigningPlatform

    def is_configured(self) -> bool:
        """True when external tooling/config indicates production signing is armed."""

    def sign(self, request: SigningRequest) -> SigningResult:
        """Sign or refuse. Must fail closed if configured but unable to sign."""

    def verify(self, package_path: Path, *, signature_path: Path | None = None) -> bool:
        """Return True if signature verifies; False if unsigned; raise on tamper."""


class UnsignedDevelopmentProvider:
    """Default provider: packages remain unsigned development artifacts."""

    def __init__(self, platform: SigningPlatform) -> None:
        self.platform = platform

    def is_configured(self) -> bool:
        return False

    def sign(self, request: SigningRequest) -> SigningResult:
        return SigningResult(
            signed=False,
            package_path=request.package_path,
            method="unsigned_development",
            detail=(
                f"Phase F: {self.platform.value} signing not configured; "
                "emitting unsigned development package."
            ),
            evidence={"signing_required": False, "trust_tier": "development"},
        )

    def verify(self, package_path: Path, *, signature_path: Path | None = None) -> bool:
        return False


SIG_SIDECAR_SUFFIX = ".orae-sig.json"
SIG_SCHEMA = "orae.package_signature/v1"


def fixture_signing_enabled() -> bool:
    """Development/test fixture signer (deterministic sidecar — not production trust)."""
    return os.environ.get("ORAE_SIGN_FIXTURE", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }


def signature_sidecar_path(package_path: Path) -> Path:
    return Path(str(package_path) + SIG_SIDECAR_SUFFIX)


def write_fixture_signature(
    package_path: Path,
    *,
    platform: SigningPlatform,
    signer_id: str = "orae-fixture-signer",
    method: str = "fixture_detached",
) -> SigningResult:
    """
    Write a deterministic detached signature sidecar for tests/dev.

    Not a production cryptographic signature — proves evidence chain wiring.
    """
    pkg = Path(package_path)
    if not pkg.is_file():
        raise SigningError(f"Cannot fixture-sign missing package: {pkg}")
    digest = sha256_file(pkg)
    sig_path = signature_sidecar_path(pkg)
    payload = {
        "schema": SIG_SCHEMA,
        "platform": platform.value,
        "method": method,
        "signer_id": signer_id,
        "package_sha256": digest,
        "package_path": pkg.name,
        "trust_tier": "fixture",
    }
    sig_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return SigningResult(
        signed=True,
        package_path=pkg,
        method=method,
        detail=f"Fixture detached signature written: {sig_path.name}",
        evidence={
            "signing_required": True,
            "trust_tier": "fixture",
            "signer_id": signer_id,
            "signature_sha256": sha256_file(sig_path),
        },
        signature_path=sig_path,
    )


def verify_fixture_signature(
    package_path: Path, *, signature_path: Path | None = None
) -> bool:
    """Verify fixture sidecar. Raises SigningError on tamper / mismatch."""
    pkg = Path(package_path)
    if not pkg.is_file():
        raise SigningError(f"Package missing for signature verify: {pkg}")
    sig = Path(signature_path) if signature_path else signature_sidecar_path(pkg)
    if not sig.is_file():
        return False
    try:
        raw = json.loads(sig.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SigningError(f"Corrupt signature sidecar: {sig}: {exc}") from exc
    if raw.get("schema") != SIG_SCHEMA:
        raise SigningError(f"Invalid signature schema in {sig}")
    expected = str(raw.get("package_sha256") or "").lower()
    actual = sha256_file(pkg)
    if expected != actual:
        raise SigningError(
            f"Signature integrity failure for {pkg}\n"
            f"signature claims: {expected}\n"
            f"package actual:   {actual}"
        )
    return True


def require_file(path: Path, label: str) -> Path:
    if not path.is_file():
        raise SigningError(f"{label} missing: {path}")
    return path


__all__ = [
    "CredentialRef",
    "SIG_SCHEMA",
    "SIG_SIDECAR_SUFFIX",
    "SigningError",
    "SigningPlatform",
    "SigningProvider",
    "SigningRequest",
    "SigningResult",
    "UnsignedDevelopmentProvider",
    "fixture_signing_enabled",
    "require_file",
    "signature_sidecar_path",
    "verify_fixture_signature",
    "write_fixture_signature",
]
