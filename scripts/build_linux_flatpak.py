#!/usr/bin/env python3
"""Phase 23 — build Orae Aevara Flatpak via flatpak-builder."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.installer_config import load_installer_config

FLATPAK_DIR = ROOT / "packaging" / "linux" / "flatpak"
MANIFEST = FLATPAK_DIR / "org.oraeaevara.OraeAevara.yml"
DEFAULT_REPO = ROOT / "dist" / "flatpak-repo"
_config = load_installer_config()
DEFAULT_BUNDLE = ROOT / "dist" / "linux" / _config.linux_flatpak_name()


def build_flatpak(*, build_dir: Path, repo_dir: Path, bundle_path: Path) -> None:
    if shutil.which("flatpak-builder") is None:
        print("error: flatpak-builder not found on PATH")
        print("Install: flatpak install flathub org.flatpak.Builder")
        sys.exit(1)

    build_dir.mkdir(parents=True, exist_ok=True)
    repo_dir.mkdir(parents=True, exist_ok=True)
    bundle_path.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            "flatpak-builder",
            "--force-clean",
            "--repo",
            str(repo_dir),
            str(build_dir),
            str(MANIFEST),
        ],
        check=True,
        cwd=ROOT,
    )

    subprocess.run(
        [
            "flatpak",
            "build-bundle",
            str(repo_dir),
            str(bundle_path),
            "org.oraeaevara.OraeAevara",
            "x86_64",
        ],
        check=True,
        cwd=ROOT,
    )
    print(f"Flatpak bundle: {bundle_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara Flatpak")
    parser.add_argument("--build-dir", type=Path, default=ROOT / "dist" / "flatpak-build")
    parser.add_argument("--repo-dir", type=Path, default=DEFAULT_REPO)
    parser.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE)
    args = parser.parse_args()
    build_flatpak(build_dir=args.build_dir, repo_dir=args.repo_dir, bundle_path=args.bundle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
