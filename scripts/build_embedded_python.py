#!/usr/bin/env python3
"""
Phase 20.6 — build embedded Python runtime for Orae Aevara.

Developer/build machine only. Downloads the official embeddable CPython distribution
and pre-installs locked API dependencies. End users never run pip or Poetry.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = Path(__file__).with_name("requirements-embedded.txt")
DEFAULT_PYTHON_VERSION = "3.10.11"
GET_PIP_URL = "https://bootstrap.pypa.io/get-pip.py"


def _platform_embed_url(version: str) -> tuple[str, str]:
    if sys.platform != "win32":
        raise RuntimeError(
            "Embedded Python build currently supports Windows only. "
            "Use WSL/Linux packaging in a future phase."
        )
    return (
        f"python-{version}-embed-amd64.zip",
        f"https://www.python.org/ftp/python/{version}/python-{version}-embed-amd64.zip",
    )


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url}")
    with urllib.request.urlopen(url, timeout=120) as resp:
        dest.write_bytes(resp.read())


def _configure_embed_pth(python_dir: Path) -> None:
    pth_files = list(python_dir.glob("python*._pth"))
    if not pth_files:
        raise FileNotFoundError(f"No python*._pth in {python_dir}")
    site_packages = python_dir / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)
    for pth in pth_files:
        text = pth.read_text(encoding="utf-8")
        lines = [line.rstrip() for line in text.splitlines()]
        if not any(line.strip() == "import site" for line in lines):
            lines.append("import site")
        if not any("site-packages" in line for line in lines):
            lines.append(str(site_packages.relative_to(python_dir)).replace("\\", "/"))
        pth.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _install_pip(python_exe: Path, python_dir: Path) -> None:
    get_pip = python_dir / "_get-pip.py"
    _download(GET_PIP_URL, get_pip)
    subprocess.run([str(python_exe), str(get_pip)], check=True, cwd=python_dir)
    get_pip.unlink(missing_ok=True)


def _install_requirements(python_exe: Path) -> None:
  subprocess.run(
        [
            str(python_exe),
            "-m",
            "pip",
            "install",
            "--no-cache-dir",
            "-r",
            str(REQUIREMENTS),
        ],
        check=True,
        cwd=ROOT,
    )


def _verify_imports(python_exe: Path) -> None:
    subprocess.run(
        [
            str(python_exe),
            "-c",
            "import fastapi, uvicorn, pydantic; print('embedded imports ok')",
        ],
        check=True,
    )


def build(*, output_dir: Path, version: str, force: bool) -> None:
    zip_name, url = _platform_embed_url(version)
    python_dir = output_dir.resolve()
    if python_dir.exists():
        if not force:
            if (python_dir / "python.exe").is_file():
                print(f"Embedded Python already exists: {python_dir}")
                print("Use --force to rebuild.")
                return
        shutil.rmtree(python_dir)
    python_dir.mkdir(parents=True, exist_ok=True)

    archive = python_dir.parent / zip_name
    if not archive.is_file():
        _download(url, archive)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(python_dir)

    _configure_embed_pth(python_dir)
    python_exe = python_dir / "python.exe"
    _install_pip(python_exe, python_dir)
    _install_requirements(python_exe)
    _verify_imports(python_exe)
    print(f"Embedded Python ready: {python_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build embedded Python for Orae Aevara")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "embedded_python",
        help="Destination for embedded interpreter (default: embedded_python/)",
    )
    parser.add_argument("--python-version", default=DEFAULT_PYTHON_VERSION)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    build(output_dir=args.output_dir, version=args.python_version, force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
