#!/usr/bin/env python3
"""Phase 25.C7 — build Linux AppImage + Flatpak release bundles."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.installer_assets import copy_release_metadata_to
from release.installer_config import linux_output_dir, load_installer_config


def build_linux_release(*, python_bin: str | None = None, skip_flatpak: bool = False) -> Path:
    config = load_installer_config()
    output_dir = linux_output_dir()
    output_dir.mkdir(parents=True, exist_ok=True)

    appimage_cmd = [
        sys.executable,
        str(ROOT / "scripts" / "build_linux_appimage.py"),
        "--output-dir",
        str(output_dir),
    ]
    if python_bin:
        appimage_cmd.extend(["--python", python_bin])

    print("=== Linux AppImage ===")
    subprocess.run(appimage_cmd, cwd=ROOT, check=True)

    if not skip_flatpak:
        print("\n=== Linux Flatpak ===")
        flatpak_cmd = [
            sys.executable,
            str(ROOT / "scripts" / "build_linux_flatpak.py"),
            "--bundle",
            str(output_dir / config.linux_flatpak_name()),
        ]
        result = subprocess.run(flatpak_cmd, cwd=ROOT, check=False)
        if result.returncode != 0:
            print("warning: Flatpak build failed or flatpak-builder unavailable — AppImage still produced")

    copy_release_metadata_to(output_dir)
    print(f"\nLinux release artifacts -> {output_dir.relative_to(ROOT)}")
    return output_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara Linux release bundles")
    parser.add_argument("--python", dest="python_bin", default=None)
    parser.add_argument("--skip-flatpak", action="store_true")
    args = parser.parse_args()
    try:
        build_linux_release(python_bin=args.python_bin, skip_flatpak=args.skip_flatpak)
    except subprocess.CalledProcessError as exc:
        print(f"Linux release build failed: {exc}", file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:  # noqa: BLE001
        print(f"Linux release build failed: {exc}", file=sys.stderr)
        return 1
    print("BUILD_LINUX_RELEASE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
