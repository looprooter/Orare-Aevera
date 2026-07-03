#!/usr/bin/env python3
"""Generate Tauri icon set from the Orae Aevara application PNG."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SRC = ROOT / "AstroApp" / "assets" / "images" / "icon.png"
DEFAULT_OUT = ROOT / "tauri" / "src-tauri" / "icons"

# Apple iconset entries for iconutil (macOS .icns)
MACOS_ICONSET: tuple[tuple[int, str], ...] = (
    (16, "icon_16x16.png"),
    (32, "icon_16x16@2x.png"),
    (32, "icon_32x32.png"),
    (64, "icon_32x32@2x.png"),
    (128, "icon_128x128.png"),
    (256, "icon_128x128@2x.png"),
    (256, "icon_256x256.png"),
    (512, "icon_256x256@2x.png"),
    (512, "icon_512x512.png"),
    (1024, "icon_512x512@2x.png"),
)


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
    _build_icns(dest, image)
    print(f"Wrote Tauri icons under {dest.relative_to(ROOT)}")


def _build_icns(dest: Path, image) -> None:
    """Generate macOS icon.icns (requires macOS iconutil, or pre-existing icns)."""
    from PIL import Image

    icns_path = dest / "icon.icns"
    iconset = dest / "icon.iconset"
    if iconset.exists():
        shutil.rmtree(iconset)
    iconset.mkdir(parents=True)

    for size, filename in MACOS_ICONSET:
        resized = image.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(iconset / filename, format="PNG")

    if sys.platform == "darwin" and shutil.which("iconutil"):
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset.resolve()), "-o", str(icns_path.resolve())],
            check=True,
        )
        shutil.rmtree(iconset)
        print(f"  wrote {icns_path.name} (macOS iconutil)")
        return

    shutil.rmtree(iconset, ignore_errors=True)
    if icns_path.is_file():
        print(f"  kept existing {icns_path.name} (iconutil unavailable on this host)")
    else:
        print(
            "  warning: icon.icns not generated — run this script on macOS before "
            "packaging/macos/build_macos.sh, or use: cd tauri && npx tauri icon ../AstroApp/assets/images/icon.png"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Tauri icon assets")
    parser.add_argument("--src", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    build_icons(src=args.src.resolve(), dest=args.out.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
