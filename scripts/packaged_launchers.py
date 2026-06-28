"""Copy sealed installer launcher templates from packaging/launchers/."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHERS = ROOT / "packaging" / "launchers"
PRODUCT_VERSION = "1.0.1"


def _render(template_name: str, **replacements: str) -> str:
    text = (LAUNCHERS / template_name).read_text(encoding="utf-8")
    for key, value in replacements.items():
        text = text.replace(f"{{{key}}}", value)
    return text


def write_sealed_entrypoints(package_root: Path) -> None:
    from release.installer_seal import UNIX_BIN_NAME, WINDOWS_EXE_NAME

    if sys.platform == "win32":
        (package_root / "OraeAevara.bat").write_text(
            _render(
                "OraeAevara.bat",
                PRODUCT_VERSION=PRODUCT_VERSION,
                WINDOWS_EXE_NAME=WINDOWS_EXE_NAME,
            ),
            encoding="utf-8",
        )
        (package_root / "stop_orae_aevara.bat").write_text(
            _render("stop_orae_aevara.bat", WINDOWS_EXE_NAME=WINDOWS_EXE_NAME),
            encoding="utf-8",
        )
    else:
        (package_root / "OraeAevara.sh").write_text(
            _render("OraeAevara.sh", UNIX_BIN_NAME=UNIX_BIN_NAME),
            encoding="utf-8",
        )
        (package_root / "stop_orae_aevara_packaged.sh").write_text(
            (LAUNCHERS / "stop_orae_aevara_packaged.sh").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        for path in (package_root / "OraeAevara.sh", package_root / "stop_orae_aevara_packaged.sh"):
            path.chmod(0o755)
