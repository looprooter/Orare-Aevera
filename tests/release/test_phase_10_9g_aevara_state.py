"""Phase 10.9G — Aevaran temporal state lock tests."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class AevaraStateTests(unittest.TestCase):
    def setUp(self) -> None:
        sys.path.insert(0, str(ROOT))

    def test_lock_file_exists_and_verifies(self) -> None:
        from release.aevara_state import load_aevara_state_lock, verify_aevara_state

        state = load_aevara_state_lock()
        errors = verify_aevara_state(state)
        self.assertEqual(errors, [], errors)

    def test_fingerprint_fields_present(self) -> None:
        from release.aevara_state import load_aevara_state_lock

        state = load_aevara_state_lock()
        for field in (
            "wasm_sha256",
            "contract_hash",
            "calendar_model_id",
            "cosmology_version",
            "artifact_pack_version",
            "e2e_test_vector_hash",
            "utc_policy_signature",
            "temporal_fingerprint_sha256",
            "contract_verification_signature",
        ):
            self.assertIn(field, state, field)

    def test_installer_assets_embeds_state(self) -> None:
        text = (ROOT / "release" / "installer_assets.py").read_text(encoding="utf-8")
        self.assertIn("copy_aevara_state_to_release", text)


if __name__ == "__main__":
    unittest.main()
