"""
JSON stdin/stdout engine query CLI (Phase 25.1 / Engine Contract v1 / Runtime C2).

Release-mode clients invoke embedded Python without FastAPI::

    echo '{"operation":"health"}' | python -m engine.query
    echo '{"op":"cosmology.live","params":{"t":631152000}}' | python -m engine.query
"""

from __future__ import annotations

import json
import sys
from typing import Any

from engine.contract_v1 import error_response
from engine.json_serializer import canonicalize_json
from engine.runtime_interface import normalize_runtime_input
from engine.runtime_selector import get_runtime_engine


def run_request(raw: str) -> dict[str, Any]:
    operation: str | None = None
    try:
        req = normalize_runtime_input(raw)
        operation = req.get("op")
        runtime = get_runtime_engine()
        return runtime.query(req)
    except NotImplementedError as exc:
        return error_response(operation=operation, message=str(exc))
    except Exception as exc:  # noqa: BLE001 — CLI boundary
        return error_response(operation=operation, message=str(exc))


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        raw = json.dumps({"operation": "health"})
    response = run_request(raw)
    sys.stdout.write(canonicalize_json(response))
    ok = response.get("status") == "ok" or response.get("ok") is True
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
