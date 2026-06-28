"""Phase 26E.3 — authoritative forbidden-runtime artifact scanning."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

TEXT_SCAN_SUFFIXES = frozenset(
    {
        ".js",
        ".html",
        ".htm",
        ".json",
        ".txt",
        ".bat",
        ".cmd",
        ".sh",
        ".flag",
        ".desktop",
        ".xml",
        ".ts",
        ".tsx",
        ".css",
        ".iss",
    }
)
BINARY_SKIP_SUFFIXES = frozenset(
    {
        ".wasm",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".zip",
        ".apk",
        ".aab",
        ".ipa",
        ".AppImage",
        ".ico",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".bin",
        ".dat",
    }
)
DOC_SKIP_SUFFIXES = frozenset({".md", ".rst"})

FORBIDDEN_RUNTIME_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("http_url", re.compile(r"https?://", re.I)),
    ("loopback_ip", re.compile(r"127\.0\.0\.1", re.I)),
    ("localhost", re.compile(r"\blocalhost\b", re.I)),
    ("uvicorn", re.compile(r"\buvicorn\b", re.I)),
    ("fastapi", re.compile(r"\bFastAPI\b")),
    ("api_server", re.compile(r"api\.server", re.I)),
    ("engine_query_cli", re.compile(r"python\s+-m\s+engine\.query", re.I)),
    ("process_builder", re.compile(r"ProcessBuilder\s*\(", re.I)),
    ("npm_install", re.compile(r"npm\s+install", re.I)),
    ("cargo_build", re.compile(r"cargo\s+build", re.I)),
)

# Android / static-export scanners reuse subset of release patterns.
NETWORK_URL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("expo_public_api", re.compile(r"EXPO_PUBLIC_API_URL", re.I)),
    ("expo_public_cosmic", re.compile(r"EXPO_PUBLIC_COSMIC_API_URL", re.I)),
    ("loopback_ip", re.compile(r"http://127\.0\.0\.1:8000", re.I)),
    ("localhost", re.compile(r"http://localhost:8000", re.I)),
    ("android_emulator", re.compile(r"http://10\.0\.2\.2:8000", re.I)),
)


@dataclass
class ScanResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    forbidden_hits: list[str] = field(default_factory=list)

    def merge(self, other: ScanResult) -> None:
        self.errors.extend(other.errors)
        self.forbidden_hits.extend(other.forbidden_hits)
        if not other.ok:
            self.ok = False


def scan_text(text: str, *, patterns: tuple[tuple[str, re.Pattern[str]], ...] | None = None) -> list[str]:
    """Return forbidden pattern labels found in text."""
    hits: list[str] = []
    for label, pattern in patterns or FORBIDDEN_RUNTIME_PATTERNS:
        if pattern.search(text):
            hits.append(label)
    return hits


def _should_scan_file(path: Path) -> bool:
    if not path.is_file():
        return False
    suffix = path.suffix
    if suffix in BINARY_SKIP_SUFFIXES or suffix in DOC_SKIP_SUFFIXES:
        return False
    if suffix in TEXT_SCAN_SUFFIXES:
        return True
    return suffix == "" and path.name in ("AppRun", "OraeAevara")


def scan_tree(
    root: Path,
    *,
    extra_roots: Iterable[Path] | None = None,
    patterns: tuple[tuple[str, re.Pattern[str]], ...] | None = None,
) -> ScanResult:
    """Recursively scan staged production assets for forbidden runtime dependency strings."""
    result = ScanResult(ok=True)
    scan_roots = [root, *(extra_roots or ())]

    for scan_root in scan_roots:
        if not scan_root.is_dir():
            continue
        for path in sorted(scan_root.rglob("*")):
            if not _should_scan_file(path):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = path.relative_to(root) if path.is_relative_to(root) else path
            for label, pattern in patterns or FORBIDDEN_RUNTIME_PATTERNS:
                if pattern.search(text):
                    hit = f"{rel}: forbidden {label}"
                    result.forbidden_hits.append(hit)
                    result.errors.append(hit)

    result.ok = not result.errors
    return result


def scan_paths(
    paths: Iterable[Path],
    *,
    patterns: tuple[tuple[str, re.Pattern[str]], ...] | None = None,
    limit: int | None = None,
) -> ScanResult:
    """Scan explicit file paths (e.g. frontend/dist JS bundles)."""
    result = ScanResult(ok=True)
    for index, path in enumerate(paths):
        if limit is not None and index >= limit:
            break
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = path
        for label, pattern in patterns or NETWORK_URL_PATTERNS:
            if pattern.search(text):
                hit = f"{rel}: forbidden {label}"
                result.forbidden_hits.append(hit)
                result.errors.append(hit)
    result.ok = not result.errors
    return result
