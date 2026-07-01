#!/usr/bin/env python3
"""One-off helper: finalize frontend/dist from nested export."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.artifact_scan import scan_ui_bundle_strict
from release.frontend_provenance import write_fpr
from scripts.build_static_frontend import _stage_wasm_in_export

src = ROOT / "frontend" / "dist_build"
if not src.is_dir():
    src = ROOT / "frontend" / "dist" / "dist_new"
if not src.is_dir():
    src = ROOT / "frontend" / "dist_new"
out = ROOT / "frontend" / "dist"
# Populate dist in-place (dist may be locked empty — copy files without rmtree).
out.mkdir(parents=True, exist_ok=True)
for item in src.iterdir():
    dest = out / item.name
    if item.is_dir():
        if dest.exists():
            shutil.copytree(item, dest, dirs_exist_ok=True)
        else:
            shutil.copytree(item, dest)
    else:
        shutil.copy2(item, dest)
favicon = ROOT / "AstroApp" / "assets" / "images" / "favicon.png"
if favicon.is_file():
    shutil.copy2(favicon, out / "favicon.ico")
_stage_wasm_in_export(out)
purity = scan_ui_bundle_strict(out)
if not purity.ok:
    print("purity failed:", purity.forbidden_hits[:10])
    raise SystemExit(1)
write_fpr(out, runtime_mode="release")
print("FRONTEND_DIST_OK", out)
