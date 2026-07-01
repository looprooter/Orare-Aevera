#!/usr/bin/env python3
"""Real device validation helpers — Phase 9 (verification only)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VECTORS_PATH = ROOT / "tests" / "device" / "real_device_test_vectors.json"
REPORTS_DIR = ROOT / "dist" / "device" / "reports"
FINGERPRINT_REGISTRY_PATH = ROOT / "contract" / "device" / "aevaran_device_fingerprint_registry.json"
DEPLOYMENT_REPORT_PATH = ROOT / "dist" / "ci" / "aevaran_store_deployment_report.json"

PLATFORMS = ("ios", "android", "desktop", "web")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def envelope_hash(envelope: dict[str, Any]) -> str:
    payload = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_vectors() -> list[dict[str, Any]]:
    doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    return list(doc["test_vectors"])


def query_reference(op: str, params: dict[str, Any]) -> dict[str, Any]:
    from engine.wasm_bridge import wasm_call_engine

    wire = json.dumps({"op": op, "params": params}, separators=(",", ":"))
    raw = wasm_call_engine(wire)
    return json.loads(raw)


def build_reference_report(*, platform: str = "reference") -> dict[str, Any]:
    """Reference = certified WASM replay (Node export or wasmtime oracle)."""
    cached = REPORTS_DIR / "reference.json"
    if cached.is_file():
        ref = json.loads(cached.read_text(encoding="utf-8"))
        if ref.get("results"):
            return {**ref, "platform": platform}

    ios = load_device_report("ios")
    if ios and ios.get("results"):
        return {**ios, "platform": platform}

    try:
        return _build_reference_from_wasmtime(platform=platform)
    except Exception:
        raise RuntimeError(
            "no device reference available — run npm run export:device-reports first"
        ) from None


def _build_reference_from_wasmtime(*, platform: str) -> dict[str, Any]:
    from scripts.update_channel_lib import load_version_registry

    registry = load_version_registry()
    active = registry.get("active_release")
    record = registry["releases"][active]

    results: list[dict[str, Any]] = []
    for vector in load_vectors():
        op = vector["op"]
        params = dict(vector.get("params") or {})
        envelope = query_reference(op, params)
        results.append(
            {
                "id": vector["id"],
                "op": op,
                "params": params,
                "status": envelope.get("status"),
                "error": envelope.get("error"),
                "envelope_hash": envelope_hash(envelope),
            }
        )

    return {
        "schema": "orae-device-validation-report/v1",
        "platform": platform,
        "release_version": active,
        "wasm_bundle_hash": record.get("wasm_bundle_hash"),
        "certificate_hash": record.get("certificate_hash"),
        "captured_at": utc_now_iso(),
        "results": results,
    }


def load_device_report(platform: str) -> dict[str, Any] | None:
    path = REPORTS_DIR / f"{platform}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def compare_to_reference(report: dict[str, Any], reference: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    ref_by_id = {item["id"]: item for item in reference["results"]}

    if report.get("wasm_bundle_hash") and reference.get("wasm_bundle_hash"):
        if report["wasm_bundle_hash"] != reference["wasm_bundle_hash"]:
            errors.append(f"{report.get('platform')}: wasm_bundle_hash != reference")

    for item in report.get("results", []):
        vid = item["id"]
        ref = ref_by_id.get(vid)
        if not ref:
            errors.append(f"{report.get('platform')}: unknown vector {vid}")
            continue
        if item.get("envelope_hash") != ref.get("envelope_hash"):
            errors.append(
                f"{report.get('platform')}: {vid} hash mismatch "
                f"({item.get('envelope_hash')} != {ref.get('envelope_hash')})"
            )
        if item.get("status") != ref.get("status"):
            errors.append(f"{report.get('platform')}: {vid} status mismatch")
        if item.get("error") != ref.get("error"):
            errors.append(f"{report.get('platform')}: {vid} error mismatch")

    return errors


def append_fingerprint_entry(entry: dict[str, Any]) -> None:
    FINGERPRINT_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if FINGERPRINT_REGISTRY_PATH.is_file():
        registry = json.loads(FINGERPRINT_REGISTRY_PATH.read_text(encoding="utf-8"))
    else:
        registry = {
            "schema": "orae-device-fingerprint-registry/v1",
            "registry_version": "1.0.0",
            "entries": [],
        }

    entries: list[dict[str, Any]] = list(registry.get("entries") or [])
    fingerprint_key = json.dumps(
        {
            "platform": entry.get("platform"),
            "build_id": entry.get("build_id"),
            "wasm_bundle_hash": entry.get("wasm_bundle_hash"),
            "vector_hashes": entry.get("vector_hashes"),
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    entry_hash = sha256_bytes(fingerprint_key.encode("utf-8"))
    if any(e.get("entry_hash") == entry_hash for e in entries):
        return

    entry["entry_hash"] = entry_hash
    entry["recorded_at"] = entry.get("recorded_at") or utc_now_iso()
    entries.append(entry)
    registry["entries"] = entries
    FINGERPRINT_REGISTRY_PATH.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
