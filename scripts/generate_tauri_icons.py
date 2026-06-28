#!/usr/bin/env python3
"""Generate Tauri icon set from the Orae Aevara application PNG."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = ROOT / "AstroApp" / "assets" / "images" / "icon.png"
DEFAULT_OUT = ROOT / "tauri" / "src-tauri" / "icons"


def build_icons(*, src: Path, dest: Path) -> None:
    try:
        from PIL import Image
    except ImportError as exc:
        raise SystemExit("Pillow is required. Run: poetry run python scripts/generate_tauri_icons.py") from exc

    if not src.is_file():
        raise FileNotFoundError(f"Icon source not found: {src}")

    dest.mkdir(parents=True, exist_ok=True)
    image = Image.open(src).convert("RGBA")

    sizes = {
        "32x32.png": 32,
        "128x128.png": 128,
        "128x128@2x.png": 256,
        "icon.png": 512,
    }
    for name, size in sizes.items():
        resized = image.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(dest / name, format="PNG")

    image.resize((256, 256), Image.Resampling.LANCZOS).save(dest / "icon.ico", format="ICO")
    print(f"Wrote Tauri icons under {dest.relative_to(ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Tauri icon assets")
    parser.add_argument("--src", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    build_icons(src=args.src.resolve(), dest=args.out.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
