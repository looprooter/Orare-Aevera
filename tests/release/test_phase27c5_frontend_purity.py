"""Phase 27C.5 — frontend release purity tests."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class FrontendReleasePurityTests(unittest.TestCase):
    def test_purity_scanner_detects_dev_leak(self) -> None:
        from release.artifact_scan import scan_ui_bundle_strict

        dist = ROOT / "frontend" / "dist"
        if not dist.is_dir():
            self.skipTest("frontend/dist not built")

        result = scan_ui_bundle_strict(dist)
        self.assertTrue(result.ok, msg="\n".join(result.forbidden_hits))

    def test_dev_transport_not_in_release_bundle(self) -> None:
        dist = ROOT / "frontend" / "dist"
        if not dist.is_dir():
            self.skipTest("frontend/dist not built")

        forbidden = (
            "DevHttpTransport",
            "FastAPI dev server",
            "poetry run python -m api.server",
            "http://localhost:8000",
        )
        hits: list[str] = []
        for js in dist.rglob("*.js"):
            text = js.read_text(encoding="utf-8", errors="ignore")
            for needle in forbidden:
                if needle in text:
                    hits.append(f"{js.relative_to(ROOT)}: {needle}")
        self.assertEqual(hits, [])

    def test_metro_offline_stub_files_exist(self) -> None:
        stubs = (
            ROOT / "AstroApp" / "src" / "engine" / "devTransport.release.stub.ts",
            ROOT / "AstroApp" / "src" / "config" / "endpoints.release.stub.ts",
        )
        for path in stubs:
            self.assertTrue(path.is_file(), msg=str(path))


if __name__ == "__main__":
    unittest.main()
