#!/usr/bin/env python3
"""Generate OraeAevara.ico from the JWST-inspired application icon PNG."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT / "AstroApp" / "assets" / "images" / "icon.png"
DEFAULT_OUT = ROOT / "packaging" / "windows" / "OraeAevara.ico"


def build_ico(*, src: Path, dest: Path, sizes: tuple[int, ...] = (16, 32, 48, 64, 128, 256)) -> None:
    try:
        from PIL import Image
    except ImportError as exc:
        raise SystemExit("Pillow is required. Run: poetry run python scripts/build_app_icon_ico.py") from exc

    if not src.is_file():
        raise FileNotFoundError(f"Icon source not found: {src}")

    image = Image.open(src).convert("RGBA")
    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, format="ICO", sizes=[(s, s) for s in sizes])
    print(f"Wrote {dest.relative_to(ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build OraeAevara.ico for Windows packaging")
    parser.add_argument("--src", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    build_ico(src=args.src.resolve(), dest=args.out.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
