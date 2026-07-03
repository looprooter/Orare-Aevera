#!/usr/bin/env python3
"""
Golden coverage generation — engine oracle only (ReleaseEngineRuntime).

Produces wire-format lookup keys matching AstroApp JSON.stringify({ op, params }).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
UI_COVERAGE_PATH = ROOT / "tests" / "engine_contract" / "ui_coverage.json"
VECTORS_PATH = ROOT / "tests" / "engine_contract" / "v1_vectors.json"
MANIFEST_PATH = ROOT / "engine" / "contract_surface_manifest.json"
REPORT_PATH = ROOT / "dist" / "wasm" / "golden_coverage_report.json"

# Phase 10.6 — calendar ops resolve via embedded artifact in WASM, not golden replay.
WASM_ARTIFACT_CALENDAR_PREFIX = "calendar."


def is_wasm_artifact_calendar_op(op: str) -> bool:
    return op.startswith(WASM_ARTIFACT_CALENDAR_PREFIX) or op == "calendar"

# Param key order must match AstroApp/src/lib/calendarApi.ts wire payloads.
_FRONTEND_PARAM_ORDER: dict[str, list[str]] = {
    "calendar.navigate.month": ["zodiac_window_index", "direction"],
    "calendar.navigate.year": ["zodiac_window_index", "direction"],
    "calendar.month": ["zodiac_window_index"],
    "calendar.snapshot": ["t"],
    "calendar.zodiac": ["t"],
    "cosmology.live": ["t", "include_direct", "include_derived"],
    "cosmology.state": ["t"],
}


def frontend_wire_key(op: str, params: dict[str, Any]) -> str:
    """Lookup key matching AstroApp transport JSON.stringify({ op, params })."""
    ordered = _order_params(op, params)
    return json.dumps({"op": op, "params": ordered}, separators=(",", ":"))


def _order_params(op: str, params: dict[str, Any]) -> dict[str, Any]:
    order = _FRONTEND_PARAM_ORDER.get(op)
    if not order:
        return params
    out: dict[str, Any] = {}
    for key in order:
        if key in params:
            out[key] = params[key]
    for key, value in params.items():
        if key not in out:
            out[key] = value
    return out


def load_ui_coverage() -> dict[str, Any]:
    return json.loads(UI_COVERAGE_PATH.read_text(encoding="utf-8"))


def build_contract_surface_manifest() -> dict[str, Any]:
    from engine.engine_version import CONTRACT_OPERATIONS, ENGINE_CONTRACT_VERSION

    ui = load_ui_coverage()
    static_ops = {entry["op"] for entry in ui["static_requests"]}
    derived_ops = {entry["op"] for entry in ui["derived_from_calendar_now"]}
    all_ui_ops = static_ops | derived_ops
    artifact_ops = {op for op in all_ui_ops if is_wasm_artifact_calendar_op(op)}
    golden_ops = all_ui_ops - artifact_ops

    return {
        "schema": "orae-contract-surface/v1",
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "contract_operations": sorted(CONTRACT_OPERATIONS),
        "ui_static_ops": sorted(static_ops),
        "ui_derived_ops": sorted(derived_ops),
        "ui_required_ops": sorted(all_ui_ops),
        "ui_wasm_artifact_ops": sorted(artifact_ops),
        "ui_golden_ops": sorted(golden_ops),
    }


def _resolve_derived_params(
    spec: dict[str, Any],
    calendar_now: dict[str, Any],
) -> dict[str, Any] | None:
    if "params_from" in spec:
        field = spec["params_from"]
        value = calendar_now.get(field)
        if value is None:
            return None
        return {field: value}

    params: dict[str, Any] = {}
    raw = spec.get("params") or {}
    for key, source in raw.items():
        if key.endswith("_from"):
            field = str(source)
            value = calendar_now.get(field)
            if value is None:
                return None
            param_key = key[: -len("_from")]
            params[param_key] = value
        else:
            params[key] = source
    return params


def collect_ui_requests() -> list[dict[str, Any]]:
    ui = load_ui_coverage()
    requests: list[dict[str, Any]] = []

    for entry in ui["static_requests"]:
        requests.append(
            {
                "id": entry["id"],
                "op": entry["op"],
                "params": dict(entry.get("params") or {}),
                "source": "ui_static",
            }
        )

    return requests


def collect_derived_requests(calendar_now_result: dict[str, Any]) -> list[dict[str, Any]]:
    ui = load_ui_coverage()
    requests: list[dict[str, Any]] = []

    for entry in ui["derived_from_calendar_now"]:
        params = _resolve_derived_params(entry, calendar_now_result)
        if params is None:
            continue
        requests.append(
            {
                "id": entry["id"],
                "op": entry["op"],
                "params": params,
                "source": "ui_derived",
            }
        )

    return requests


def collect_v1_vector_requests() -> list[dict[str, Any]]:
    from engine.contract_v1 import parse_contract_input

    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
    requests: list[dict[str, Any]] = []
    for vector in vectors:
        req = parse_contract_input(json.dumps(vector["input"]))
        requests.append(
            {
                "id": vector["id"],
                "op": req["op"],
                "params": dict(req.get("params") or {}),
                "source": "v1_vector",
            }
        )
    return requests


def generate_golden_outputs() -> tuple[dict[str, str], dict[str, Any]]:
    import os
    import sys

    sys.path.insert(0, str(ROOT))
    os.environ.setdefault("ORACLE_CALENDAR_MODE", "artifact")
    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"

    from engine.json_serializer import canonicalize_json
    from engine.runtime_interface import ReleaseEngineRuntime

    runtime = ReleaseEngineRuntime()
    golden: dict[str, str] = {}
    report_entries: list[dict[str, Any]] = []
    query_cache: dict[str, dict[str, Any]] = {}

    pack_now_path = ROOT / "wasm" / "calendar" / "artifact_pack.json"
    pack_now_result: dict[str, Any] = {}
    if pack_now_path.is_file():
        pack_body = json.loads(pack_now_path.read_text(encoding="utf-8"))
        pack_now = pack_body.get("now")
        if isinstance(pack_now, dict):
            pack_now_result = pack_now

    def _query(op: str, params: dict[str, Any]) -> dict[str, Any]:
        cache_key = frontend_wire_key(op, params)
        if cache_key not in query_cache:
            query_cache[cache_key] = runtime.query({"op": op, "params": params})
        return query_cache[cache_key]

    now_envelope = _query("calendar.now", {})
    now_result = (
        pack_now_result
        if pack_now_result
        else (
            now_envelope.get("result", {})
            if now_envelope.get("status") == "ok"
            else {}
        )
    )

    all_requests: list[dict[str, Any]] = []
    all_requests.extend(collect_v1_vector_requests())
    for entry in collect_ui_requests():
        if entry["op"] == "calendar.now" and not entry["params"]:
            continue
        all_requests.append(entry)
    if now_result:
        all_requests.extend(collect_derived_requests(now_result))

    seen_keys: set[str] = set()

    def _store(op: str, params: dict[str, Any], req_spec: dict[str, Any], envelope: dict[str, Any]) -> None:
        if is_wasm_artifact_calendar_op(op):
            report_entries.append(
                {
                    "id": req_spec["id"],
                    "op": op,
                    "params": params,
                    "lookup_key_kind": "wasm_artifact",
                    "lookup_key": None,
                    "source": req_spec["source"],
                    "status": envelope.get("status"),
                    "bytes": None,
                }
            )
            print(f"  artifact (skip golden): {req_spec['id']}")
            return
        wire_key = frontend_wire_key(op, params)
        canonical_key = canonicalize_json({"op": op, "params": params})
        payload = canonicalize_json(envelope)
        for key, key_kind in ((wire_key, "wire"), (canonical_key, "canonical")):
            if key in seen_keys:
                continue
            seen_keys.add(key)
            golden[key] = payload
            report_entries.append(
                {
                    "id": req_spec["id"],
                    "op": op,
                    "params": params,
                    "lookup_key_kind": key_kind,
                    "lookup_key": key,
                    "source": req_spec["source"],
                    "status": envelope.get("status"),
                    "bytes": len(payload),
                }
            )
            print(f"  golden: {req_spec['id']} [{key_kind}] ({len(payload)} bytes)")

    if now_envelope:
        _store(
            "calendar.now",
            {},
            {"id": "calendar_now", "source": "ui_static"},
            now_envelope,
        )

    for req_spec in all_requests:
        op = req_spec["op"]
        params = req_spec["params"]
        envelope = _query(op, params)
        _store(op, params, req_spec, envelope)

    manifest = build_contract_surface_manifest()
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    golden_covered_ops = {
        entry["op"]
        for entry in report_entries
        if entry["status"] == "ok" and entry.get("lookup_key_kind") != "wasm_artifact"
    }
    missing_golden_ops = sorted(set(manifest["ui_golden_ops"]) - golden_covered_ops)

    report = {
        "schema": "orae-golden-coverage-report/v1",
        "entry_count": len(golden),
        "entries": report_entries,
        "ui_required_ops": manifest["ui_required_ops"],
        "ui_golden_ops": manifest["ui_golden_ops"],
        "ui_wasm_artifact_ops": manifest["ui_wasm_artifact_ops"],
        "covered_ops": sorted(golden_covered_ops),
        "missing_ui_ops": missing_golden_ops,
        "complete": len(missing_golden_ops) == 0,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return golden, report


def verify_golden_coverage(golden: dict[str, str] | None = None) -> dict[str, Any]:
    import os
    import sys

    from engine.json_serializer import canonicalize_json

    if golden is None:
        golden_path = ROOT / "wasm" / "golden" / "canonical_outputs.json"
        golden = json.loads(golden_path.read_text(encoding="utf-8"))

    ui = load_ui_coverage()
    manifest = build_contract_surface_manifest()
    missing: list[dict[str, Any]] = []

    def _check(op: str, params: dict[str, Any], req_id: str) -> None:
        if is_wasm_artifact_calendar_op(op):
            return
        wire_key = frontend_wire_key(op, params)
        canonical_key = canonicalize_json({"op": op, "params": params})
        if wire_key not in golden and canonical_key not in golden:
            missing.append({"id": req_id, "op": op, "params": params, "wire_key": wire_key})

    for entry in ui["static_requests"]:
        _check(entry["op"], dict(entry.get("params") or {}), entry["id"])

    # Derived cosmology checks use calendar.now engine snapshot at verify time.
    sys.path.insert(0, str(ROOT))
    os.environ.setdefault("ORACLE_CALENDAR_MODE", "artifact")
    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"
    from engine.runtime_interface import ReleaseEngineRuntime

    # Derived cosmology checks align with WASM artifact calendar.now when packed.
    pack_now_path = ROOT / "wasm" / "calendar" / "artifact_pack.json"
    now_result: dict[str, Any] = {}
    if pack_now_path.is_file():
        pack_body = json.loads(pack_now_path.read_text(encoding="utf-8"))
        pack_now = pack_body.get("now")
        if isinstance(pack_now, dict):
            now_result = pack_now
    if not now_result:
        now_envelope = ReleaseEngineRuntime().query({"op": "calendar.now", "params": {}})
        if now_envelope.get("status") == "ok":
            now_result = now_envelope.get("result", {})
    if now_result:
        for derived in collect_derived_requests(now_result):
            _check(derived["op"], derived["params"], derived["id"])

    return {
        "complete": len(missing) == 0,
        "missing": missing,
        "ui_required_ops": manifest["ui_required_ops"],
        "ui_golden_ops": manifest["ui_golden_ops"],
        "golden_entry_count": len(golden),
    }
