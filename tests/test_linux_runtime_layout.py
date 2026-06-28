"""Phase 23 — Linux bundled runtime layout tests."""

from __future__ import annotations

from pathlib import Path

from scripts.runtime_layout import ARTIFACT_ID, resolve_layout

ROOT = Path(__file__).resolve().parents[1]


def test_linux_bundled_layout_from_launcher_dir(tmp_path: Path):
    venv_python = tmp_path / "runtime" / "venv" / "bin" / "python"
    venv_python.parent.mkdir(parents=True)
    venv_python.write_text("", encoding="utf-8")
    launcher = tmp_path / "launcher" / "orae_aevara_launcher.py"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("", encoding="utf-8")
    layout = resolve_layout(launcher)
    assert layout.mode == "linux_bundled"
    assert layout.python_exe == venv_python
    assert layout.is_packaged
    assert layout.runtime_state_dir == tmp_path / "user" / ".orae_aevara"


def test_dev_layout_unchanged_without_packaged_python(tmp_path: Path):
    launcher = tmp_path / "scripts" / "orae_aevara_launcher.py"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("", encoding="utf-8")
    layout = resolve_layout(launcher)
    assert layout.mode == "dev"
    assert layout.python_exe is None


def test_repo_dev_layout_still_resolves():
    layout = resolve_layout(ROOT / "scripts" / "orae_aevara_launcher.py")
    embedded = (ROOT / "embedded_python" / "python.exe").is_file()
    assert layout.mode in ("dev", "embedded_dev")
    assert layout.artifact_dir.name == ARTIFACT_ID
