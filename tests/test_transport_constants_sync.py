"""Phase 5J — COSMOLOGY → WASM transport constant synchronization."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TransportConstantsSyncTests(unittest.TestCase):
    def test_export_matches_cosmology_mayan_epoch(self) -> None:
        from COSMOLOGY.utils.constants import MAYAN_EPOCH
        from buildlib.transport_constants_sync import (
            MANIFEST_PATH,
            export_transport_constants,
        )

        manifest = export_transport_constants(verify_only=True)
        expected_ms = int(round(MAYAN_EPOCH.timestamp() * 1000.0))
        actual = manifest["constants"]["MAYAN_EPOCH_UNIX_MS"]["value"]
        self.assertEqual(actual, expected_ms)
        self.assertEqual(actual, 1_356_088_297_000)
        self.assertTrue(MANIFEST_PATH.is_file())

    def test_engine_time_does_not_own_epoch(self) -> None:
        from buildlib.transport_constants_sync import assert_engine_time_consumes_generated

        assert_engine_time_consumes_generated()

    def test_generated_rust_has_no_handwritten_epoch_in_engine_time(self) -> None:
        source = (ROOT / "wasm" / "src" / "engine_time.rs").read_text(encoding="utf-8")
        self.assertNotRegex(source, r"const\s+MAYAN_EPOCH_UNIX_MS\s*=")
        self.assertIn("generated/transport_constants.rs", source)

    def test_manifest_declares_cosmology_provenance(self) -> None:
        import json

        manifest = json.loads(
            (ROOT / "wasm" / "generated" / "transport_constants.manifest.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(manifest["source"], "COSMOLOGY/utils/constants.py")
        self.assertEqual(manifest["schema"], "orae-transport-constants/v1")


if __name__ == "__main__":
    unittest.main()
