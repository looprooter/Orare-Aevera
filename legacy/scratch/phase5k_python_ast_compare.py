#!/usr/bin/env python3
"""Phase 5K — Python AST comparison at live-interrogated t (read-only)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from CALENDAR.api.CalendarQueryAPI import CalendarQueryAPI
from CALENDAR.provider.artifact_loader import frozen_zodiac_window_index_at, load_frozen_artifact
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

LIVE_T = 428028921.736
LIVE_UTC_MS = 1783361218736
LIVE_AST = {"day": 25, "month": 4, "year": 14, "ordinal": 25, "panel_index": 162}


def main() -> int:
    api = CalendarQueryAPI(mode="artifact", artifact_id="calendar_v1-1-1")
    ast = api.ast_calendar_at(LIVE_T)
    bundle = load_frozen_artifact("calendar_v1-1-1")
    panel = frozen_zodiac_window_index_at(bundle, LIVE_T)
    utc = datetime.fromtimestamp(LIVE_UTC_MS / 1000, tz=timezone.utc)
    cosmo_t = mayan_seconds_since_epoch(utc)
    out = {
        "live_t": LIVE_T,
        "live_utc_ms": LIVE_UTC_MS,
        "live_utc": utc.isoformat(),
        "python_ast": ast,
        "python_panel_index": panel,
        "live_ast": LIVE_AST,
        "ast_match": ast == {"day": LIVE_AST["day"], "month": LIVE_AST["month"], "year": LIVE_AST["year"]},
        "panel_match": panel == LIVE_AST["panel_index"],
        "cosmology_t": cosmo_t,
        "delta_t": LIVE_T - cosmo_t,
    }
    out_path = Path(__file__).resolve().parent / "phase5k_python_compare.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
