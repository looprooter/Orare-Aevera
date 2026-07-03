"""Deterministic SHA-256 helpers for release manifests (Phase 25.C6)."""

from __future__ import annotations

import hashlib
from pathlib import Path

IGNORE_DIR_NAMES = frozenset({"__pycache__", ".git", ".pytest_cache", "node_modules"})
IGNORE_FILE_SUFFIXES = frozenset({".pyc", ".pyo"})


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_tree(
    root: Path,
    *,
    include_suffixes: frozenset[str] | None = None,
) -> str:
    """
    Deterministic directory hash: sorted relative paths + file contents.

    Does not include mtimes or permission bits.
    """
    if not root.is_dir():
        raise FileNotFoundError(f"tree root not found: {root}")

    digest = hashlib.sha256()
    for path in sorted(_iter_files(root, include_suffixes=include_suffixes)):
        rel = path.relative_to(root).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _iter_files(root: Path, *, include_suffixes: frozenset[str] | None) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORE_DIR_NAMES for part in path.relative_to(root).parts):
            continue
        if path.suffix in IGNORE_FILE_SUFFIXES:
            continue
        if include_suffixes is not None and path.suffix not in include_suffixes:
            continue
        files.append(path)
    return files
