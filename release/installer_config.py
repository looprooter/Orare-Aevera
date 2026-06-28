"""Unified installer metadata (Phase 25.C7)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from release.constants import product_release_version, read_engine_version_constants

ROOT = Path(__file__).resolve().parents[1]

SUPPORTED_PLATFORMS = ("windows", "linux", "android", "ios", "desktop-tauri")


@dataclass(frozen=True)
class InstallerConfig:
    product_name: str
    version: str
    engine_contract_version: str
    wasm_engine_version: str
    calendar_artifact_id: str
    supported_platforms: tuple[str, ...]

    def artifact_basename(self) -> str:
        return f"OraeAevara-v{self.version}"

    def windows_setup_name(self) -> str:
        return "OraeAevara_Setup.exe"

    def windows_portable_name(self) -> str:
        return "OraeAevara_Portable.zip"

    def linux_appimage_name(self) -> str:
        return f"OraeAevara-v{self.version}-x86_64.AppImage"

    def linux_flatpak_name(self) -> str:
        return "org.oraeaevara.OraeAevara.flatpak"

    def android_apk_name(self) -> str:
        return f"OraeAevara-v{self.version}.apk"

    def android_aab_name(self) -> str:
        return f"OraeAevara-v{self.version}.aab"

    def ios_ipa_name(self) -> str:
        return f"OraeAevara-v{self.version}.ipa"

    def as_dict(self) -> dict[str, str | tuple[str, ...]]:
        return {
            "product_name": self.product_name,
            "version": self.version,
            "engine_contract_version": self.engine_contract_version,
            "wasm_engine_version": self.wasm_engine_version,
            "calendar_artifact_id": self.calendar_artifact_id,
            "supported_platforms": self.supported_platforms,
        }


def load_installer_config() -> InstallerConfig:
    constants = read_engine_version_constants()
    return InstallerConfig(
        product_name="Orae Aevara",
        version=product_release_version(),
        engine_contract_version=str(constants["engine_contract_version"]),
        wasm_engine_version=str(constants["wasm_engine_version"]),
        calendar_artifact_id=str(constants["calendar_artifact_id"]),
        supported_platforms=SUPPORTED_PLATFORMS,
    )


def windows_output_dir() -> Path:
    return ROOT / "dist" / "windows"


def linux_output_dir() -> Path:
    return ROOT / "dist" / "linux"


def android_output_dir() -> Path:
    return ROOT / "dist" / "android"


def ios_output_dir() -> Path:
    return ROOT / "dist" / "ios"


def desktop_tauri_output_dir() -> Path:
    return ROOT / "dist" / "desktop-tauri"


def windows_staging_dir() -> Path:
    return ROOT / "dist" / "OraeAevara_staging"
