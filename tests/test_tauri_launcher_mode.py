"""Phase 24 — Tauri launcher mode tests."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "scripts" / "orae_aevara_launcher.py"


def _load_launcher_module():
    spec = importlib.util.spec_from_file_location("orae_aevara_launcher", LAUNCHER)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_ui_mode_defaults_to_browser(monkeypatch):
    monkeypatch.delenv("ORAE_UI_MODE", raising=False)
    mod = _load_launcher_module()
    assert mod._ui_mode() == ""
    assert mod._should_open_external_browser() is True


def test_ui_mode_tauri_skips_browser(monkeypatch):
    monkeypatch.setenv("ORAE_UI_MODE", "tauri")
    mod = _load_launcher_module()
    assert mod._ui_mode() == "tauri"
    assert mod._should_open_external_browser() is False


def test_tauri_project_config_exists():
    config = ROOT / "tauri" / "src-tauri" / "tauri.conf.json"
    assert config.is_file()
    text = config.read_text(encoding="utf-8")
    assert "Orae Aevara" in text
    assert "127.0.0.1:8000" in text
