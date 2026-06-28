"""Phase 20.6 — runtime layout resolution tests."""

from __future__ import annotations

from pathlib import Path

from scripts.runtime_layout import ARTIFACT_ID, resolve_layout

ROOT = Path(__file__).resolve().parents[2]


def test_dev_layout_from_scripts_launcher():
    layout = resolve_layout(ROOT / "scripts" / "orae_aevara_launcher.py")
    embedded = (ROOT / "embedded_python" / "python.exe").is_file()
    assert layout.mode == ("embedded_dev" if embedded else "dev")
    assert layout.package_root == ROOT
    assert layout.runtime_src == ROOT
    assert layout.artifact_dir.name == ARTIFACT_ID


def test_embedded_dev_layout_when_embedded_python_present(tmp_path: Path):
    embedded = tmp_path / "embedded_python"
    embedded.mkdir()
    (embedded / "python.exe").write_text("", encoding="utf-8")
    launcher = tmp_path / "scripts" / "orae_aevara_launcher.py"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("", encoding="utf-8")
    layout = resolve_layout(launcher)
    assert layout.mode == "embedded_dev"
    assert layout.python_exe == embedded / "python.exe"


def test_packaged_layout_from_launcher_dir(tmp_path: Path):
    python_dir = tmp_path / "runtime" / "python"
    python_dir.mkdir(parents=True)
    (python_dir / "python.exe").write_text("", encoding="utf-8")
    launcher = tmp_path / "launcher" / "orae_aevara_launcher.py"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("", encoding="utf-8")
    layout = resolve_layout(launcher)
    assert layout.mode == "embedded"
    assert layout.runtime_src == tmp_path / "runtime"
    assert layout.runtime_state_dir == tmp_path / "user" / ".orae_aevara"
