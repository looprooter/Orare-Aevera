"""BUILD_GRAPH Phase D — native platform artifact production.

Host-gated compile orchestration for desktop shells (Tauri) and mobile
package registration (Expo/EAS outputs). Never rebuilds science.
Never creates REL packages.

Law:
  BUILD_GRAPH produces certified platform adapters.
  Snapshotter records them.
  REL packages them.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from buildlib.constants import ROOT
from buildlib.platform_artifacts import (
    PlatformArtifactEmissionResult,
    PlatformArtifactError,
    emit_platform_artifacts,
    host_architecture,
    linux_desktop_shell_path,
    macos_app_bundle_path,
    runtime_bundle_digest,
    windows_desktop_shell_path,
)
from buildlib.platform_mobile import (
    MobileApplicationPackageRecord,
    register_android_application_package,
    register_ios_application_package,
)


class NativePlatformError(PlatformArtifactError):
    """Fail-closed Phase D native production error."""


@dataclass(frozen=True)
class HostRequireFlags:
    """Which platforms this host must emit when producing natively."""

    require_windows: bool = False
    require_linux: bool = False
    require_macos: bool = False

    def as_kwargs(self) -> dict[str, bool]:
        return {
            "require_windows": self.require_windows,
            "require_linux": self.require_linux,
            "require_macos": self.require_macos,
        }


@dataclass(frozen=True)
class NativeProductionResult:
    """Outcome of Phase D native production on this host."""

    emission: PlatformArtifactEmissionResult
    host_os: str
    host_architecture: str
    runtime_bundle_sha256: str | None
    compiled_desktop: bool
    mobile_registered: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    @property
    def roles(self) -> tuple[str, ...]:
        return self.emission.all_roles


def host_require_flags() -> HostRequireFlags:
    """
    Fail-closed host gating for BUILD_GRAPH native emit.

    Windows host → require Windows PE.
    Linux host → require Linux ELF.
    Darwin host → require macOS application_bundle.

    Never require foreign platforms on the wrong host.
    """
    if sys.platform == "win32":
        return HostRequireFlags(require_windows=True)
    if sys.platform.startswith("linux"):
        return HostRequireFlags(require_linux=True)
    if sys.platform == "darwin":
        return HostRequireFlags(require_macos=True)
    return HostRequireFlags()


def find_tauri_macos_app(*, root: Path | None = None) -> Path | None:
    """Locate Tauri-built .app under cargo target (native macOS build)."""
    base = (root if root is not None else ROOT).resolve()
    bundle = base / "tauri" / "src-tauri" / "target" / "release" / "bundle" / "macos"
    if not bundle.is_dir():
        return None
    preferred = (
        bundle / "OraeAevara.app",
        bundle / "Orae Aevara.app",
    )
    for path in preferred:
        if path.is_dir():
            return path
    for path in sorted(bundle.glob("*.app")):
        if path.is_dir():
            return path
    return None


def find_tauri_linux_binary(*, root: Path | None = None) -> Path | None:
    """Locate Tauri release ELF (or staged desktop binary)."""
    base = (root if root is not None else ROOT).resolve()
    candidates = (
        base / "dist" / "artifacts" / "desktop" / "tauri" / "OraeAevara",
        base / "tauri" / "src-tauri" / "target" / "release" / "orae-aevara",
        base / "tauri" / "src-tauri" / "target" / "release" / "OraeAevara",
        base
        / "tauri"
        / "src-tauri"
        / "target"
        / "x86_64-unknown-linux-gnu"
        / "release"
        / "orae-aevara",
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def locate_eas_android_outputs(*, root: Path | None = None) -> dict[str, Path]:
    """Find Expo/EAS Android outputs without compiling."""
    base = (root if root is not None else ROOT).resolve()
    found: dict[str, Path] = {}
    search_roots = (
        base / "AstroApp" / "dist",
        base / "AstroApp" / "android" / "app" / "build" / "outputs",
        base / "dist" / "mobile" / "android",
        base / "dist" / "eas" / "android",
    )
    for search in search_roots:
        if not search.exists():
            continue
        for apk in search.rglob("*.apk"):
            if apk.is_file() and "apk" not in found:
                found["apk"] = apk
        for aab in search.rglob("*.aab"):
            if aab.is_file() and "aab" not in found:
                found["aab"] = aab
    return found


def locate_eas_ios_outputs(*, root: Path | None = None) -> dict[str, Path]:
    """Find Expo/EAS iOS outputs without compiling."""
    base = (root if root is not None else ROOT).resolve()
    found: dict[str, Path] = {}
    search_roots = (
        base / "AstroApp" / "dist",
        base / "AstroApp" / "ios" / "build",
        base / "dist" / "mobile" / "ios",
        base / "dist" / "eas" / "ios",
    )
    for search in search_roots:
        if not search.exists():
            continue
        for ipa in search.rglob("*.ipa"):
            if ipa.is_file() and "ipa" not in found:
                found["ipa"] = ipa
        for app in search.rglob("*.app"):
            if app.is_dir() and "app" not in found:
                found["app"] = app
    return found


def compile_host_desktop_shell(
    *,
    root: Path | None = None,
    stage_only: bool = False,
    skip_npm: bool = False,
) -> Path:
    """
    Compile / stage the native Tauri desktop shell for *this* host only.

    Returns the staged binary path under dist/artifacts/desktop/tauri/.
    """
    base = (root if root is not None else ROOT).resolve()
    if base != ROOT.resolve():
        raise NativePlatformError(
            "Native Tauri compile only runs against the live repository root.\n"
            f"Requested root: {base}\nLive ROOT: {ROOT}"
        )

    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from build.tauri_bundle import (  # type: ignore[import-not-found]
        build_tauri_release,
        stage_desktop_tauri_tree,
    )

    binary = build_tauri_release(skip_npm=skip_npm, stage_only=stage_only)
    staged = stage_desktop_tauri_tree(binary=binary, stage_only=True)
    bin_name = "OraeAevara.exe" if sys.platform == "win32" else "OraeAevara"
    staged_bin = staged / "tauri" / bin_name
    if not staged_bin.is_file():
        raise NativePlatformError(
            f"Desktop staging completed but binary missing: {staged_bin}"
        )
    return staged_bin


def _desktop_sources_after_compile(*, root: Path) -> dict[str, Path | None]:
    """Resolve emit sources for the current host after optional compile."""
    windows_source: Path | None = None
    linux_source: Path | None = None
    macos_source: Path | None = None

    if sys.platform == "win32":
        pe = windows_desktop_shell_path(root=root)
        legacy = root / "dist" / "artifacts" / "desktop" / "tauri" / "OraeAevara.exe"
        if pe.is_file():
            windows_source = pe
        elif legacy.is_file():
            windows_source = legacy
    elif sys.platform.startswith("linux"):
        elf = find_tauri_linux_binary(root=root)
        if elf is not None:
            linux_source = elf
        elif linux_desktop_shell_path(root=root).is_file():
            linux_source = linux_desktop_shell_path(root=root)
    elif sys.platform == "darwin":
        app = find_tauri_macos_app(root=root)
        if app is not None:
            macos_source = app
        else:
            staged = root / "dist" / "artifacts" / "desktop" / "tauri" / "OraeAevara"
            bundle = macos_app_bundle_path(root=root)
            if bundle.is_dir():
                macos_source = bundle
            elif staged.is_file():
                macos_source = staged

    env_win = os.environ.get("ORAE_WINDOWS_DESKTOP_SHELL", "").strip()
    env_linux = os.environ.get("ORAE_LINUX_DESKTOP_SHELL", "").strip()
    env_mac = os.environ.get("ORAE_MACOS_DESKTOP_SHELL", "").strip()
    if env_win and Path(env_win).is_file():
        windows_source = Path(env_win)
    if env_linux and Path(env_linux).is_file():
        linux_source = Path(env_linux)
    if env_mac and Path(env_mac).exists():
        macos_source = Path(env_mac)

    return {
        "windows_source": windows_source,
        "linux_source": linux_source,
        "macos_source": macos_source,
    }


def register_mobile_from_host_outputs(
    *,
    root: Path | None = None,
    android_apk: Path | None = None,
    android_aab: Path | None = None,
    ios_app: Path | None = None,
    ios_ipa: Path | None = None,
) -> tuple[MobileApplicationPackageRecord, ...]:
    """
    Register Android/iOS packages from explicit paths, env, or Expo/EAS drops.
    Never compiles Gradle/Xcode.
    """
    base = (root if root is not None else ROOT).resolve()
    records: list[MobileApplicationPackageRecord] = []

    apk = android_apk
    aab = android_aab
    if apk is None:
        env = os.environ.get("ORAE_ANDROID_APK", "").strip()
        apk = Path(env) if env else None
    if aab is None:
        env = os.environ.get("ORAE_ANDROID_AAB", "").strip()
        aab = Path(env) if env else None
    if apk is None and aab is None:
        found = locate_eas_android_outputs(root=base)
        apk = found.get("apk")
        aab = found.get("aab")
    if apk is not None or aab is not None:
        records.append(
            register_android_application_package(root=base, apk=apk, aab=aab)
        )

    app = ios_app
    ipa = ios_ipa
    if app is None:
        env = os.environ.get("ORAE_IOS_APP", "").strip()
        app = Path(env) if env else None
    if ipa is None:
        env = os.environ.get("ORAE_IOS_IPA", "").strip()
        ipa = Path(env) if env else None
    if app is None and ipa is None:
        found = locate_eas_ios_outputs(root=base)
        app = found.get("app")
        ipa = found.get("ipa")
    if app is not None or ipa is not None:
        records.append(
            register_ios_application_package(root=base, app_bundle=app, ipa=ipa)
        )

    return tuple(records)


def produce_native_platform_artifacts(
    *,
    root: Path | None = None,
    compile_host_desktop: bool = True,
    include_mobile: bool = True,
    stage_only: bool = False,
    skip_npm: bool = False,
    require_android: bool = False,
    require_ios: bool = False,
    android_apk: Path | None = None,
    android_aab: Path | None = None,
    ios_app: Path | None = None,
    ios_ipa: Path | None = None,
    windows_source: Path | None = None,
    linux_source: Path | None = None,
    macos_source: Path | None = None,
) -> NativeProductionResult:
    """
    Phase D producer: optional host Tauri compile → emit → mobile register.

    Preserves Runtime Bundle digest across the full operation.
    """
    base = (root if root is not None else ROOT).resolve()
    before_rb = runtime_bundle_digest(root=base)
    notes: list[str] = []
    compiled = False

    if compile_host_desktop:
        if base == ROOT.resolve():
            try:
                compile_host_desktop_shell(
                    root=base, stage_only=stage_only, skip_npm=skip_npm
                )
                compiled = True
                notes.append(f"Compiled/staged host desktop shell on {sys.platform}")
            except (NativePlatformError, FileNotFoundError, OSError) as exc:
                notes.append(f"Desktop compile unavailable: {exc}")
        else:
            notes.append(
                "Skipped Tauri compile (non-live root); emit uses injected sources only"
            )

    sources = _desktop_sources_after_compile(root=base)
    if windows_source is not None:
        sources["windows_source"] = windows_source
    if linux_source is not None:
        sources["linux_source"] = linux_source
    if macos_source is not None:
        sources["macos_source"] = macos_source

    flags = host_require_flags()
    mobile_roles: list[str] = []

    if include_mobile:
        try:
            mobile_records = register_mobile_from_host_outputs(
                root=base,
                android_apk=android_apk,
                android_aab=android_aab,
                ios_app=ios_app,
                ios_ipa=ios_ipa,
            )
            for record in mobile_records:
                mobile_roles.append(record.role)
                if record.platform == "android":
                    pkg = (
                        base
                        / "dist"
                        / "artifacts"
                        / "platforms"
                        / "android"
                        / "application_package"
                    )
                    apk_p = pkg / "OraeAevara.apk"
                    aab_p = pkg / "OraeAevara.aab"
                    if apk_p.is_file():
                        os.environ["ORAE_ANDROID_APK"] = str(apk_p)
                    if aab_p.is_file():
                        os.environ["ORAE_ANDROID_AAB"] = str(aab_p)
                if record.platform == "ios":
                    pkg = (
                        base
                        / "dist"
                        / "artifacts"
                        / "platforms"
                        / "ios"
                        / "application_package"
                    )
                    app_p = pkg / "OraeAevara.app"
                    ipa_p = pkg / "OraeAevara.ipa"
                    if app_p.is_dir():
                        os.environ["ORAE_IOS_APP"] = str(app_p)
                    if ipa_p.is_file():
                        os.environ["ORAE_IOS_IPA"] = str(ipa_p)
            if mobile_records:
                notes.append("Registered mobile packages: " + ", ".join(mobile_roles))
        except Exception as exc:
            if require_android or require_ios:
                raise
            notes.append(f"Mobile registration skipped: {exc}")

    emission = emit_platform_artifacts(
        root=base,
        windows_source=sources.get("windows_source"),
        linux_source=sources.get("linux_source"),
        macos_source=sources.get("macos_source"),
        android_apk=android_apk,
        android_aab=android_aab,
        ios_app=ios_app,
        ios_ipa=ios_ipa,
        require_android=require_android,
        require_ios=require_ios,
        include_mobile=include_mobile,
        **flags.as_kwargs(),
    )

    after_rb = runtime_bundle_digest(root=base)
    if before_rb != after_rb:
        raise NativePlatformError(
            "Runtime Bundle digest changed during Phase D native production — "
            "forbidden."
        )

    return NativeProductionResult(
        emission=emission,
        host_os=sys.platform,
        host_architecture=host_architecture(),
        runtime_bundle_sha256=after_rb,
        compiled_desktop=compiled,
        mobile_registered=tuple(mobile_roles),
        notes=tuple(notes),
    )


def phase_d_status_table(*, root: Path | None = None) -> list[dict[str, Any]]:
    """Evidence helper: one row per platform role on disk."""
    from buildlib.hash_utils import sha256_file
    from buildlib.platform_mobile import (
        android_application_package_dir,
        ios_application_package_dir,
    )

    base = (root if root is not None else ROOT).resolve()
    rows: list[dict[str, Any]] = []

    win = windows_desktop_shell_path(root=base)
    rows.append(
        {
            "platform": "windows",
            "kind": "desktop_shell",
            "path": str(win) if win.is_file() else None,
            "present": win.is_file(),
            "sha256": sha256_file(win) if win.is_file() else None,
            "native_format": "PE" if win.is_file() else None,
        }
    )

    linux = linux_desktop_shell_path(root=base)
    rows.append(
        {
            "platform": "linux",
            "kind": "desktop_shell",
            "path": str(linux) if linux.is_file() else None,
            "present": linux.is_file(),
            "sha256": sha256_file(linux) if linux.is_file() else None,
            "native_format": "ELF" if linux.is_file() else None,
        }
    )

    mac = macos_app_bundle_path(root=base)
    man = mac.parent / "bundle_manifest.json"
    rows.append(
        {
            "platform": "macos",
            "kind": "application_bundle",
            "path": str(mac) if mac.is_dir() else None,
            "present": mac.is_dir(),
            "sha256": sha256_file(man) if man.is_file() else None,
            "native_format": "Mach-O.app" if mac.is_dir() else None,
        }
    )

    android_dir = android_application_package_dir(root=base)
    apk = android_dir / "OraeAevara.apk"
    aab = android_dir / "OraeAevara.aab"
    android_man = android_dir / "bundle_manifest.json"
    rows.append(
        {
            "platform": "android",
            "kind": "application_package",
            "path": str(android_dir) if android_man.is_file() else None,
            "present": android_man.is_file() and (apk.is_file() or aab.is_file()),
            "sha256": sha256_file(android_man) if android_man.is_file() else None,
            "native_format": "APK/AAB" if android_man.is_file() else None,
        }
    )

    ios_dir = ios_application_package_dir(root=base)
    ios_app = ios_dir / "OraeAevara.app"
    ios_ipa = ios_dir / "OraeAevara.ipa"
    ios_man = ios_dir / "bundle_manifest.json"
    rows.append(
        {
            "platform": "ios",
            "kind": "application_package",
            "path": str(ios_dir) if ios_man.is_file() else None,
            "present": ios_man.is_file()
            and (ios_app.is_dir() or ios_ipa.is_file()),
            "sha256": sha256_file(ios_man) if ios_man.is_file() else None,
            "native_format": ".app/IPA" if ios_man.is_file() else None,
        }
    )
    return rows


__all__ = [
    "HostRequireFlags",
    "NativePlatformError",
    "NativeProductionResult",
    "compile_host_desktop_shell",
    "find_tauri_linux_binary",
    "find_tauri_macos_app",
    "host_require_flags",
    "locate_eas_android_outputs",
    "locate_eas_ios_outputs",
    "phase_d_status_table",
    "produce_native_platform_artifacts",
    "register_mobile_from_host_outputs",
]
