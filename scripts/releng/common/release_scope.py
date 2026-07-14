"""Release scope profiles — which platforms participate in a targeted release.

Science authority (Runtime Bundle / Calendar / COSMOLOGY / UAEC) is always
validated. Platform artifact gates are narrowed to the selected scope.

Default ``all-platforms`` preserves full snapshot Artifact Gate behavior.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from releng.common.paths import KNOWN_PLATFORMS

# Shared science / non-platform roles — always verified under every scope.
SCIENCE_ARTIFACT_ROLES: frozenset[str] = frozenset(
    {
        "calendar_wasm",
        "cosmology_bundle",
        "uaec",
        "runtime_bundle",
        "frontend",
        "frontend_provenance_file",
    }
)

SCOPE_NAMES = frozenset(
    {
        "windows-only",
        "android-only",
        "ios-only",
        "linux-only",
        "macos-only",
        "all-platforms",
    }
)

_PACKAGE_SETS: Mapping[str, tuple[str, ...]] = {
    "windows-only": ("windows-installer", "windows-portable"),
    "android-only": ("android-apk", "android-aab"),
    "ios-only": ("ios-ipa",),
    "linux-only": ("linux-appimage", "linux-flatpak"),
    "macos-only": ("macos-dmg",),
    "all-platforms": (),
}


@dataclass(frozen=True)
class ReleaseScope:
    """Immutable release participation set."""

    name: str
    platforms: frozenset[str]
    packages: tuple[str, ...] = ()

    @property
    def is_all(self) -> bool:
        return self.name == "all-platforms" or self.platforms >= KNOWN_PLATFORMS

    @property
    def validated_platforms(self) -> tuple[str, ...]:
        return tuple(sorted(self.platforms))

    @property
    def excluded_platforms(self) -> tuple[str, ...]:
        return tuple(sorted(KNOWN_PLATFORMS - self.platforms))

    def includes_platform(self, platform: str) -> bool:
        if self.is_all:
            return True
        return platform.strip().lower() in self.platforms

    def to_evidence(self) -> dict[str, object]:
        return {
            "name": self.name,
            "validated_platforms": list(self.validated_platforms),
            "excluded_platforms": list(self.excluded_platforms),
            "packages": list(self.packages),
        }


def parse_release_scope(name: str | ReleaseScope | None) -> ReleaseScope:
    """Resolve a scope name. ``None`` → ``all-platforms`` (conservative default)."""
    if isinstance(name, ReleaseScope):
        return name
    if name is None or not str(name).strip():
        return release_scope("all-platforms")
    return release_scope(str(name).strip().lower())


def release_scope(name: str) -> ReleaseScope:
    key = name.strip().lower()
    if key not in SCOPE_NAMES:
        known = ", ".join(sorted(SCOPE_NAMES))
        raise ValueError(f"Unknown release scope {name!r}; expected one of: {known}")
    if key == "all-platforms":
        return ReleaseScope(
            name=key,
            platforms=frozenset(KNOWN_PLATFORMS),
            packages=_PACKAGE_SETS[key],
        )
    platform = key.removesuffix("-only")
    if platform not in KNOWN_PLATFORMS:
        raise ValueError(f"Release scope {name!r} does not map to a known platform")
    return ReleaseScope(
        name=key,
        platforms=frozenset({platform}),
        packages=_PACKAGE_SETS[key],
    )


def platform_of_artifact_role(role: str, *, explicit_platform: str | None = None) -> str | None:
    """
    Return the platform a snapshot artifact belongs to, or None if science/shared.

    Platform roles are ``{platform}.{kind}`` (e.g. ``android.application_package``).
    Flattened ``desktop_shell`` is windows/linux via ``explicit_platform``.
    """
    if explicit_platform:
        return explicit_platform.strip().lower()
    role_key = role.strip()
    if role_key in SCIENCE_ARTIFACT_ROLES:
        return None
    if "." in role_key:
        head = role_key.split(".", 1)[0].lower()
        if head in KNOWN_PLATFORMS:
            return head
    # Legacy flattened desktop_shell without platform metadata → treat as shared?
    # Callers should pass explicit_platform when known.
    return None


def artifact_role_in_scope(
    role: str,
    scope: ReleaseScope,
    *,
    explicit_platform: str | None = None,
) -> bool:
    """True when this artifact must pass the Artifact Gate for the given scope."""
    if scope.is_all:
        return True
    if role in SCIENCE_ARTIFACT_ROLES:
        return True
    platform = platform_of_artifact_role(role, explicit_platform=explicit_platform)
    if platform is None:
        # Shared / optional non-science (e.g. unknown roles): always verify.
        return True
    return scope.includes_platform(platform)


def filter_platforms(platforms: Iterable[str], scope: ReleaseScope) -> set[str]:
    wanted = {p.strip().lower() for p in platforms}
    if scope.is_all:
        return wanted
    return {p for p in wanted if scope.includes_platform(p)}


__all__ = [
    "SCIENCE_ARTIFACT_ROLES",
    "SCOPE_NAMES",
    "ReleaseScope",
    "artifact_role_in_scope",
    "filter_platforms",
    "parse_release_scope",
    "platform_of_artifact_role",
    "release_scope",
]
