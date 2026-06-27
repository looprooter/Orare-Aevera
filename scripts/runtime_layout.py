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


@dataclass(frozen=True)
class RuntimeLayout:
    package_root: Path
    mode: str  # embedded | embedded_dev | dev

    @property
    def is_embedded(self) -> bool:
        return self.mode in ("embedded", "embedded_dev")

    @property
    def runtime_src(self) -> Path:
        if self.mode == "embedded":
            return self.package_root / "runtime"
        return self.package_root

    @property
    def python_exe(self) -> Path | None:
        if self.mode == "embedded":
            return self.package_root / "runtime" / "python" / "python.exe"
        if self.mode == "embedded_dev":
            return self.package_root / "embedded_python" / "python.exe"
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
        if self.mode == "embedded":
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
        return env

    def ensure_embedded_runtime_path(self) -> None:
        """Register runtime source on embedded interpreter sys.path via .pth."""
        if not self.is_embedded or self.python_exe is None:
            return
        site_packages = self.python_exe.parent / "Lib" / "site-packages"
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
        if _embedded_python_exists(package_root / "runtime" / "python"):
            return RuntimeLayout(package_root=package_root, mode="embedded")
    package_root = script_dir.parent
    if _embedded_python_exists(package_root / "embedded_python"):
        return RuntimeLayout(package_root=package_root, mode="embedded_dev")
    if script_dir.name == "launcher" and _embedded_python_exists(package_root / "runtime" / "python"):
        return RuntimeLayout(package_root=package_root, mode="embedded")
    return RuntimeLayout(package_root=package_root, mode="dev")


def _embedded_python_exists(python_dir: Path) -> bool:
    if sys.platform == "win32":
        return (python_dir / "python.exe").is_file()
    return (python_dir / "bin" / "python3").is_file()
