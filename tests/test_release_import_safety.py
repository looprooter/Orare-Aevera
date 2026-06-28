"""Phase 25.C2 — static import safety scan for release runtime modules."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "engine"

FORBIDDEN_WASM_ESCAPE: frozenset[str] = frozenset(
    {
        "ctypes",
        "subprocess",
        "socket",
    }
)

FORBIDDEN_MODULES: frozenset[str] = frozenset(
    {
        "api",
        "api.server",
        "fastapi",
        "uvicorn",
        "requests",
        "httpx",
        "aiohttp",
    }
)

RUNTIME_MODULES: frozenset[str] = frozenset(
    {
        "runtime_interface.py",
        "runtime_selector.py",
        "runtime_wasm.py",
        "wasm_bridge.py",
        "wasm_determinism.py",
        "json_serializer.py",
        "query.py",
        "entrypoint_guard.py",
        "contract_v1.py",
        "engine_version.py",
        "runtime.py",
    }
)


def _module_matches(name: str, forbidden: str) -> bool:
    return name == forbidden or name.startswith(f"{forbidden}.")


def _collect_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module)
    return imports


class ReleaseImportSafetyTests(unittest.TestCase):
    def test_runtime_modules_have_no_forbidden_imports(self) -> None:
        violations: list[str] = []
        for filename in sorted(RUNTIME_MODULES):
            path = ENGINE_DIR / filename
            self.assertTrue(path.is_file(), f"missing runtime module: {filename}")
            imports = _collect_imports(path)
            for imp in sorted(imports):
                for forbidden in FORBIDDEN_MODULES:
                    if _module_matches(imp, forbidden):
                        violations.append(f"{filename}: import {imp}")
        self.assertEqual(violations, [])

    def test_wasm_modules_have_no_escape_imports(self) -> None:
        violations: list[str] = []
        for filename in ("runtime_wasm.py", "wasm_bridge.py"):
            path = ENGINE_DIR / filename
            imports = _collect_imports(path)
            for imp in sorted(imports):
                for forbidden in FORBIDDEN_WASM_ESCAPE:
                    if _module_matches(imp, forbidden):
                        violations.append(f"{filename}: import {imp}")
        self.assertEqual(violations, [])

    def test_engine_tree_has_no_fastapi_in_core_runtime_path(self) -> None:
        """Scan all engine/*.py — no HTTP client/server imports outside guarded code."""
        violations: list[str] = []
        for path in sorted(ENGINE_DIR.glob("*.py")):
            if path.name.startswith("__"):
                continue
            imports = _collect_imports(path)
            for imp in sorted(imports):
                for forbidden in ("fastapi", "uvicorn", "requests", "httpx"):
                    if _module_matches(imp, forbidden):
                        violations.append(f"{path.name}: import {imp}")
        self.assertEqual(violations, [])

    def test_runtime_selector_exports_required_api(self) -> None:
        from engine.runtime_selector import get_runtime_engine, get_runtime_mode

        self.assertTrue(callable(get_runtime_mode))
        self.assertTrue(callable(get_runtime_engine))

    def test_json_serializer_compact_output(self) -> None:
        from engine.json_serializer import canonicalize_json

        payload = {"b": 2, "a": 1, "nested": {"z": 1, "y": 2}}
        encoded = canonicalize_json(payload)
        self.assertNotIn(" ", encoded)
        self.assertEqual(encoded, '{"a":1,"b":2,"nested":{"y":2,"z":1}}')


if __name__ == "__main__":
    unittest.main()
