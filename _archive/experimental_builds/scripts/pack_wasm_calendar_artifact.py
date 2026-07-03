#!/usr/bin/env python3
"""Pack calendar_v1-1-1 for WASM artifact execution layer (Phase 10.6)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "wasm" / "calendar" / "artifact_pack.json"
ARTIFACT_ID = "calendar_v1-1-1"


def pack() -> Path:
    sys.path.insert(0, str(ROOT))
    os.environ.setdefault("ORACLE_CALENDAR_MODE", "artifact")
    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"

    from CALENDAR.provider.artifact_loader import load_frozen_artifact
    from engine.json_serializer import canonicalize_json
    from engine.runtime_interface import ReleaseEngineRuntime

    bundle = load_frozen_artifact(ARTIFACT_ID)
    runtime = ReleaseEngineRuntime()

    now_envelope = runtime.query({"op": "calendar.now", "params": {}})
    if now_envelope.get("status") != "ok":
        raise RuntimeError(f"calendar.now failed during pack: {now_envelope}")

    registry_envelope = runtime.query({"op": "calendar.registry", "params": {}})
    if registry_envelope.get("status") != "ok":
        raise RuntimeError(f"calendar.registry failed during pack: {registry_envelope}")

    count = bundle.zodiac_window_count
    panels: list[dict] = []
    for idx in range(count):
        panels.append(bundle.month_panel(idx))

    payload = {
        "schema": "orae-wasm-calendar-pack/v1",
        "artifact_id": ARTIFACT_ID,
        "zodiac_window_count": count,
        "now": now_envelope["result"],
        "registry": registry_envelope["result"],
        "temporal_index": bundle.temporal_index,
        "month_panels": panels,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    OUT_PATH.write_text(text + "\n", encoding="utf-8")
    print(
        f"Packed {ARTIFACT_ID} -> {OUT_PATH.relative_to(ROOT)} "
        f"({len(text)} bytes, {count} panels)"
    )
    digest = canonicalize_json({"panel_count": count, "artifact_id": ARTIFACT_ID})
    print(f"  pack fingerprint: {digest[:64]}…")
    return OUT_PATH


def main() -> int:
    try:
        pack()
    except Exception as exc:  # noqa: BLE001
        print(f"PACK_WASM_CALENDAR_ARTIFACT_FAILED: {exc}", file=sys.stderr)
        return 1
    print("PACK_WASM_CALENDAR_ARTIFACT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
