"""
Phase 20.6 — resolve Orae Aevara runtime paths for dev, embedded-dev, and packaged layouts.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

ARTIFACT_ID = "calendar_v1-1-1"
PRODUCT_VERSION = "1.0.1"
STATIC_UI_PAGES = ("index.html", "observatory.html", "calendar.html")
PACKAGED_MODES = frozenset({"embedded", "embedded_dev", "linux_bundled"})


def _embedded_python_executable(python_root: Path) -> Path:
    if sys.platform == "win32":
        return python_root / "python.exe"
    return python_root / "bin" / "python3"


def _embedded_python_exists(python_dir: Path) -> bool:
    return _embedded_python_executable(python_dir).is_file()


def _site_packages_dir(python_exe: Path) -> Path:
    if sys.platform == "win32":
        return python_exe.parent / "Lib" / "site-packages"
    embed_root = python_exe.parent.parent
    matches = sorted(embed_root.glob("lib/python*/site-packages"))
    if matches:
        return matches[-1]
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    return embed_root / "lib" / f"python{version}" / "site-packages"


@dataclass(frozen=True)
class RuntimeLayout:
    package_root: Path
    mode: str  # embedded | embedded_dev | dev

    @property
    def is_embedded(self) -> bool:
        return self.mode in PACKAGED_MODES

    @property
    def is_packaged(self) -> bool:
        return self.mode in ("embedded", "linux_bundled")

    @property
    def runtime_src(self) -> Path:
        if self.mode == "embedded":
            return self.package_root / "runtime"
        return self.package_root

    @property
    def python_exe(self) -> Path | None:
        if self.mode == "embedded":
            return _embedded_python_executable(self.package_root / "runtime" / "python")
        if self.mode == "linux_bundled":
            return self.package_root / "runtime" / "venv" / "bin" / "python"
        if self.mode == "embedded_dev":
            return _embedded_python_executable(self.package_root / "embedded_python")
        return None

    @property
    def static_frontend_dir(self) -> Path:
        return self.package_root / "frontend" / "dist"

    @property
    def artifact_dir(self) -> Path:
        return self.runtime_src / "CALENDAR" / "models" / "artifacts" / ARTIFACT_ID

    @property
    def registry_file(self) -> Path:
        return self.runtime_src / "CALENDAR" / "models" / "artifacts" / "registry.json"

    @property
    def elp_sample(self) -> Path:
        return self.runtime_src / "DATA" / "reference" / "elp82b" / "ELP1"

    @property
    def runtime_state_dir(self) -> Path:
        if self.mode in ("embedded", "linux_bundled"):
            return self.package_root / "user" / ".orae_aevara"
        return self.package_root / ".orae_aevara"

    @property
    def logs_dir(self) -> Path:
        return self.package_root / "logs"

    def api_working_directory(self) -> Path:
        return self.runtime_src

    def api_environment(self, *, api_url: str) -> dict[str, str]:
        import os

        env = os.environ.copy()
        env["ORACLE_CALENDAR_MODE"] = "artifact"
        env["ORAE_STATIC_FRONTEND_DIR"] = str(self.static_frontend_dir.resolve())
        env["PYTHONPATH"] = str(self.runtime_src.resolve())
        env["ORAE_PACKAGE_ROOT"] = str(self.package_root.resolve())
        env["ORAE_RUNTIME_MODE"] = self.mode
        env["ORAE_PRODUCT_RUNTIME"] = os.environ.get("ORAE_PRODUCT_RUNTIME", "dev")
        if env["ORAE_PRODUCT_RUNTIME"] != "release":
            env["ORAE_STARTING_API_SERVER"] = "1"
        return env

    def ensure_embedded_runtime_path(self) -> None:
        """Register runtime source on embedded interpreter sys.path via .pth."""
        if self.mode == "linux_bundled" or not self.is_embedded or self.python_exe is None:
            return
        site_packages = _site_packages_dir(self.python_exe)
        site_packages.mkdir(parents=True, exist_ok=True)
        pth = site_packages / "orae_aevara_runtime.pth"
        runtime = str(self.runtime_src.resolve())
        line = runtime + "\n"
        if not pth.is_file() or pth.read_text(encoding="utf-8") != line:
            pth.write_text(line, encoding="utf-8")


def resolve_layout(script_path: Path) -> RuntimeLayout:
    script_dir = script_path.resolve().parent
    if script_dir.name == "launcher":
        package_root = script_dir.parent
        venv_python = package_root / "runtime" / "venv" / "bin" / "python"
        if venv_python.is_file():
            return RuntimeLayout(package_root=package_root, mode="linux_bundled")
        if _embedded_python_exists(package_root / "runtime" / "python"):
            return RuntimeLayout(package_root=package_root, mode="embedded")
    package_root = script_dir.parent
    if _embedded_python_exists(package_root / "embedded_python"):
        return RuntimeLayout(package_root=package_root, mode="embedded_dev")
    if script_dir.name == "launcher" and _embedded_python_exists(package_root / "runtime" / "python"):
        return RuntimeLayout(package_root=package_root, mode="embedded")
    return RuntimeLayout(package_root=package_root, mode="dev")
