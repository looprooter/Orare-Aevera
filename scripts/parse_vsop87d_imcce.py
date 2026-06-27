#!/usr/bin/env python3
"""Download VSOP87B (J2000) from IMCCE and emit L/B/R series (Phase 9)."""

from __future__ import annotations

import json
import re
import ssl
import urllib.request
from collections import defaultdict
from pathlib import Path

BASE = "https://ftp.imcce.fr/pub/ephem/planets/vsop87"
REPO = Path(__file__).resolve().parents[1]
EPHEM = REPO / "COSMOLOGY" / "ephemeris"

FILES = {
    "earth": "VSOP87B.ear",
    "mercury": "VSOP87B.mer",
    "venus": "VSOP87B.ven",
    "mars": "VSOP87B.mar",
    "jupiter": "VSOP87B.jup",
    "saturn": "VSOP87B.sat",
    "uranus": "VSOP87B.ura",
    "neptune": "VSOP87B.nep",
}

# Phase 9 production: L0-L4, B0-B3, R0-R3 (all published terms per level up to cap)
LEVELS = {
    "L": list(range(5)),  # L0 .. L4
    "B": list(range(4)),  # B0 .. B3
    "R": list(range(4)),  # R0 .. R3
}

TERM_CAPS = {
    "L0": 500,
    "L1": 250,
    "L2": 120,
    "L3": 60,
    "L4": 30,
    "B0": 120,
    "B1": 60,
    "B2": 30,
    "B3": 15,
    "R0": 250,
    "R1": 120,
    "R2": 60,
    "R3": 30,
}


def fetch_text(name: str) -> str:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    url = f"{BASE}/{name}"
    with urllib.request.urlopen(url, timeout=120, context=ctx) as r:
        return r.read().decode("latin-1")


def parse_file(text: str) -> dict[str, list[tuple[float, float, float]]]:
    """Parse VSOP87B LBR file; VARIABLE 1=L, 2=B, 3=R."""
    series: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
    var_map = {"1": "L", "2": "B", "3": "R"}
    current = None
    degree = 0

    for line in text.splitlines():
        if "VARIABLE" in line:
            m = re.search(r"VARIABLE\s+(\d+).*T\*\*(\d+)", line)
            if m:
                v = var_map.get(m.group(1))
                if v in ("L", "B", "R"):
                    current = v
                    degree = int(m.group(2))
            continue
        if current is None:
            continue
        parts = line.split()
        if len(parts) < 19:
            continue
        try:
            a, b, c = float(parts[16]), float(parts[17]), float(parts[18])
        except ValueError:
            continue
        if a == 0.0 and b == 0.0 and c == 0.0:
            continue
        key = f"{current}{degree}"
        series[key].append((a, b, c))

    return series


def format_terms(name: str, terms: list[tuple[float, float, float]]) -> str:
    lines = [f"{name.upper()} = ["]
    for a, b, c in terms:
        lines.append(f"    ({a:.8f}, {b:.8f}, {c:.10f}),")
    lines.append("]")
    return "\n".join(lines)


def _wanted_keys() -> list[str]:
    keys: list[str] = []
    for var, degrees in LEVELS.items():
        for d in degrees:
            keys.append(f"{var}{d}")
    return keys


def _emit_file(path: Path, header: str, blocks: list[str]) -> None:
    path.write_text(
        "\n".join([header, "# fmt: off", ""] + blocks + ["", "# fmt: on", ""]) + "\n",
        encoding="utf-8",
    )


def build_audit(all_counts: dict) -> str:
    lines = [
        "# Phase 9 — VSOP87B Coefficient Audit",
        "",
        "Source: IMCCE VSOP87B (`ftp.imcce.fr/pub/ephem/planets/vsop87`).",
        "",
        "## Pre-Phase 9 production (truncation)",
        "",
        "| Body | L | B | R |",
        "|------|---|---|---|",
        "| Earth | L0-L2 | B0 only | R0-R1 |",
        "| Planets | **L0 only** | B0-B1 | R0-R1 |",
        "",
        "## Phase 9 target",
        "",
        "Minimum: **L0-L3**, **B0-B2**, **R0-R2** per body.",
        "Implemented: **L0-L4**, **B0-B3**, **R0-R3** (all IMCCE terms up to per-level caps).",
        "",
        "## Term counts after Phase 9 fetch",
        "",
        "| Body | " + " | ".join(_wanted_keys()) + " |",
        "|------|" + "|".join(["---"] * len(_wanted_keys())) + "|",
    ]
    for body in FILES:
        c = all_counts.get(body, {})
        row = [body]
        for k in _wanted_keys():
            avail = c.get(f"{k}_available", 0)
            used = c.get(f"{k}_used", 0)
            row.append(f"{used}/{avail}" if avail else "—")
        lines.append("| " + " | ".join(row) + " |")
    lines.extend(
        [
            "",
            "## Expected impact",
            "",
            "- **Longitude (L1-L4)**: largest gain for outer planets; fixes multi-degree heliocentric errors.",
            "- **Latitude (B2-B3)**: refines ecliptic z for vector comparisons.",
            "- **Radius (R2-R3)**: reduces position_error_km for Mars–Neptune.",
            "",
            "No Horizons fitting — coefficients are published VSOP87B only.",
            "",
            "## Production wiring (Phase 9)",
            "",
            "| Body | Module | Evaluation |",
            "|------|--------|------------|",
            "| Earth | `vsop87_data.py` (legacy) | mean L + L0–L2 × 1e-8 rad; B0; R0–R1 |",
            "| Planets | `vsop87_planet_l_data.py` + `vsop87_planet_rb_data.py` | `_eval_series_physical` (radians / AU) |",
            "",
            "Expanded Earth coefficients live in `vsop87_earth_expanded.py` for audit reference; the Sun path keeps the proven legacy subset until a barycentric review (Phase 10+).",
            "",
            "Planet longitude must **not** use the legacy `1e-8` scale or mean-longitude offset — IMCCE VSOP87B L series are already in radians.",
        ]
    )
    return "\n".join(lines) + "\n"


def _emit_series_index(all_counts: dict) -> None:
    """Emit Python module wiring L/B/R level lists per body."""
    planets = [p for p in FILES if p != "earth"]
    lines = [
        '"""Auto-generated VSOP87B series index (Phase 9). Do not edit by hand."""',
        "from __future__ import annotations",
        "",
        "from COSMOLOGY.ephemeris import vsop87_earth_expanded as _earth",
        "from COSMOLOGY.ephemeris import vsop87_planet_l_data as _l",
        "from COSMOLOGY.ephemeris import vsop87_planet_rb_data as _rb",
        "",
        "PLANET_L0_CONSTANT: dict[str, float] = {",
    ]
    for p in planets:
        lines.append(f'    "{p}": _l.{p.upper()}_L0[0][0],')
    lines.append("}")
    lines.extend(
        [
            "",
            "def _levels(mod, prefix: str, letter: str, n: int) -> list:",
            "    out = []",
            "    for i in range(n + 1):",
            '        name = f"{prefix}_{letter}{i}"',
            "        if hasattr(mod, name):",
            "            out.append(getattr(mod, name))",
            "    return out",
            "",
            "PLANET_L_SERIES: dict[str, list] = {",
        ]
    )
    for p in planets:
        lines.append(f'    "{p}": _levels(_l, "{p.upper()}", "L", 4),')
    lines.extend(["}", "", "PLANET_B_SERIES: dict[str, list] = {"])
    for p in planets:
        lines.append(f'    "{p}": _levels(_rb, "{p.upper()}", "B", 3),')
    lines.extend(["}", "", "PLANET_R_SERIES: dict[str, list] = {"])
    for p in planets:
        lines.append(f'    "{p}": _levels(_rb, "{p.upper()}", "R", 3),')
    lines.extend(
        [
            "}",
            "",
            "EARTH_L_SERIES = _levels(_earth, 'EARTH', 'L', 4)",
            "EARTH_B_SERIES = _levels(_earth, 'EARTH', 'B', 3)",
            "EARTH_R_SERIES = _levels(_earth, 'EARTH', 'R', 3)",
            "EARTH_L0_CONSTANT = _earth.EARTH_L0[0][0]",
            "IMPLEMENTATION_LEVEL = 'VSOP87B_L0-L4_B0-B3_R0-R3'",
            "",
        ]
    )
    path = EPHEM / "vsop87_series_index.py"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> None:
    wanted = _wanted_keys()
    l_blocks: list[str] = []
    rb_blocks: list[str] = []
    earth_blocks: list[str] = []
    all_counts: dict[str, dict[str, int]] = {}

    for planet, fname in FILES.items():
        print(f"Fetching {planet}...")
        text = fetch_text(fname)
        all_s = parse_file(text)
        counts: dict[str, int] = {}
        planet_blocks: list[str] = []

        for key in wanted:
            available = all_s.get(key, [])
            cap = TERM_CAPS.get(key, 9999)
            terms = available[:cap]
            counts[f"{key}_available"] = len(available)
            counts[f"{key}_used"] = len(terms)
            if not terms:
                continue
            var = f"{planet.upper()}_{key}"
            planet_blocks.append(format_terms(var, terms))
            planet_blocks.append("")

        all_counts[planet] = counts

        if planet == "earth":
            earth_blocks.extend(planet_blocks)
        else:
            for block in planet_blocks:
                if "_L" in block.split("=")[0]:
                    l_blocks.append(block)
                else:
                    rb_blocks.append(block)

    _emit_file(
        EPHEM / "vsop87_planet_l_data.py",
        "# VSOP87B (J2000) L series — IMCCE Phase 9\n# Longitude in physical radians (use _eval_series_physical in pipeline).",
        l_blocks,
    )
    _emit_file(
        EPHEM / "vsop87_planet_rb_data.py",
        "# VSOP87B (J2000) B/R series — IMCCE Phase 9\n# B rad, R AU (physical units in pipeline).",
        rb_blocks,
    )
    _emit_file(
        EPHEM / "vsop87_earth_expanded.py",
        "# VSOP87B (J2000) Earth L/B/R expansions — IMCCE Phase 9",
        earth_blocks,
    )

    audit_path = REPO / "docs" / "PHASE9_COEFFICIENT_AUDIT.md"
    audit_path.write_text(build_audit(all_counts), encoding="utf-8")
    meta = REPO / "COSMOLOGY" / "models" / "vsop87b" / "term_counts.json"
    meta.parent.mkdir(parents=True, exist_ok=True)
    meta.write_text(json.dumps(all_counts, indent=2) + "\n", encoding="utf-8")

    _emit_series_index(all_counts)

    print(f"Wrote {EPHEM / 'vsop87_planet_l_data.py'}")
    print(f"Wrote {EPHEM / 'vsop87_planet_rb_data.py'}")
    print(f"Wrote {EPHEM / 'vsop87_earth_expanded.py'}")
    print(f"Wrote {audit_path}")


if __name__ == "__main__":
    main()
