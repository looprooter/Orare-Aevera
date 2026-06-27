#!/usr/bin/env python3
"""
Phase 20.1 — Orae Aevara application icon generator.

JWST-inspired six-spike stellar diffraction motif on near-black field.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "AstroApp" / "assets" / "images"

SIZE = 1024
BG_RGB = (4, 4, 6)
# Warm gold-white stellar palette
CORE_COLOR = np.array([1.0, 0.94, 0.78], dtype=np.float32)
SPIKE_COLOR = np.array([1.0, 0.88, 0.62], dtype=np.float32)
HALO_COLOR = np.array([1.0, 0.82, 0.45], dtype=np.float32)

# JWST hexagonal mirror: six primary spikes every 60°, offset 30° from horizontal.
SPIKE_ANGLES_DEG = (30, 90, 150, 210, 270, 330)


def _grid(size: int) -> tuple[np.ndarray, np.ndarray]:
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    x = x - (size - 1) * 0.5
    y = y - (size - 1) * 0.5
    return x, y


def _radial(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.sqrt(x * x + y * y)


def _spike_intensity(
    x: np.ndarray,
    y: np.ndarray,
    angle_deg: float,
    *,
    length: float,
    width: float,
) -> np.ndarray:
    theta = math.radians(angle_deg)
    ux, uy = math.cos(theta), math.sin(theta)
    along = x * ux + y * uy
    across = -x * uy + y * ux
    along_pos = np.clip(along, 0.0, None)
    along_falloff = np.exp(-(along_pos / length) ** 2 * 1.35)
    across_falloff = np.exp(-(across / width) ** 2 * 2.2)
    return along_falloff * across_falloff


def render_star_field(*, transparent_bg: bool = False) -> Image.Image:
    x, y = _grid(SIZE)
    r = _radial(x, y)

    # Soft outer halo
    halo = np.exp(-(r / 210.0) ** 2) * 0.22
    halo += np.exp(-(r / 95.0) ** 2) * 0.18

    # Bright core
    core = np.exp(-(r / 34.0) ** 2) * 1.0
    core += np.exp(-(r / 12.0) ** 2) * 1.35
    core = np.clip(core, 0.0, 1.65)

    spikes = np.zeros_like(r)
    for angle in SPIKE_ANGLES_DEG:
        spikes += _spike_intensity(x, y, angle, length=430.0, width=11.5)
        spikes += _spike_intensity(x, y, angle, length=300.0, width=5.5) * 0.55
    spikes = np.clip(spikes * 0.95, 0.0, 1.35)

    intensity = np.clip(core + spikes * 0.92 + halo, 0.0, 1.85)
    intensity = 1.0 - np.exp(-intensity * 1.15)

    rgb = (
        CORE_COLOR * core[..., None]
        + SPIKE_COLOR * spikes[..., None] * 0.85
        + HALO_COLOR * halo[..., None] * 0.55
    )
    rgb = np.clip(rgb * intensity[..., None] * 1.05, 0.0, 1.0)

    if transparent_bg:
        alpha = np.clip(intensity * 1.05, 0.0, 1.0)
        rgba = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
        rgba[..., :3] = rgb
        rgba[..., 3] = alpha
        arr = (rgba * 255.0).astype(np.uint8)
        return Image.fromarray(arr, mode="RGBA")

    bg = np.array(BG_RGB, dtype=np.float32) / 255.0
    composite = bg * (1.0 - intensity[..., None]) + rgb * intensity[..., None]
    arr = (np.clip(composite, 0.0, 1.0) * 255.0).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def render_monochrome() -> Image.Image:
    x, y = _grid(SIZE)
    r = _radial(x, y)
    core = np.exp(-(r / 34.0) ** 2) + np.exp(-(r / 12.0) ** 2) * 0.8
    spikes = np.zeros_like(r)
    for angle in SPIKE_ANGLES_DEG:
        spikes += _spike_intensity(x, y, angle, length=430.0, width=11.5)
    intensity = np.clip(core + spikes * 0.85, 0.0, 1.6)
    intensity = 1.0 - np.exp(-intensity)
    alpha = (intensity * 255.0).astype(np.uint8)
    rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    rgba[..., 0] = 255
    rgba[..., 1] = 255
    rgba[..., 2] = 255
    rgba[..., 3] = alpha
    return Image.fromarray(rgba, mode="RGBA")


def render_background() -> Image.Image:
    return Image.new("RGB", (SIZE, SIZE), BG_RGB)


def save_exports() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    master = render_star_field(transparent_bg=False)
    transparent = render_star_field(transparent_bg=True)
    foreground = transparent.copy()
    background = render_background()
    monochrome = render_monochrome()

    master.save(OUT_DIR / "icon.png", optimize=True)
    transparent.save(OUT_DIR / "icon-transparent.png", optimize=True)
    foreground.save(OUT_DIR / "android-icon-foreground.png", optimize=True)
    background.save(OUT_DIR / "android-icon-background.png", optimize=True)
    monochrome.save(OUT_DIR / "android-icon-monochrome.png", optimize=True)

    for edge in (32, 64, 128, 512):
        master.resize((edge, edge), Image.Resampling.LANCZOS).save(
            OUT_DIR / f"icon-{edge}.png",
            optimize=True,
        )

    master.resize((48, 48), Image.Resampling.LANCZOS).save(
        OUT_DIR / "favicon.png",
        optimize=True,
    )
    transparent.resize((76, 76), Image.Resampling.LANCZOS).save(
        OUT_DIR / "splash-icon.png",
        optimize=True,
    )

    print(f"Wrote Orae Aevara icon assets -> {OUT_DIR}")
    for path in sorted(OUT_DIR.glob("*.png")):
        print(f"  {path.name} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    save_exports()
