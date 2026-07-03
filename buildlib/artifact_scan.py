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

# Phase 27C.5 — strict UI bundle rules (frontend/dist static export only).
UI_STRICT_FORBIDDEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("localhost_dev_port", re.compile(r"localhost:8000", re.I)),
    ("loopback_url", re.compile(r"http://127\.0\.0\.1", re.I)),
    ("loopback_ip", re.compile(r"127\.0\.0\.1")),
    ("fastapi", re.compile(r"\bfastapi\b", re.I)),
    ("api_server", re.compile(r"api\.server", re.I)),
    ("dev_http_transport", re.compile(r"DevHttpTransport")),
    ("dev_api_banner", re.compile(r"Dev API not reachable")),
    ("dev_api_hint", re.compile(r"poetry run python -m api", re.I)),
    ("baked_api_url", re.compile(r'"cosmicApiUrl"\s*:\s*"https?://')),
    ("baked_api_url_alt", re.compile(r'"apiUrl"\s*:\s*"https?://')),
    ("android_emulator_api", re.compile(r"http://10\.0\.2\.2:8000", re.I)),
    ("lan_api", re.compile(r"http://192\.168\.\d+\.\d+:8000", re.I)),
)

UI_FRAMEWORK_ALLOWLIST: tuple[re.Pattern[str], ...] = (
    re.compile(r"hostname:'localhost',path:"),
    re.compile(r"scheme:'http'\}\}"),
    re.compile(r"'http://'\+.*debuggerHost"),
)

# Tauri embedded WebView origins — not dev-server localhost leaks.
UI_EMBEDDED_SHELL_ALLOWLIST: tuple[re.Pattern[str], ...] = (
    re.compile(r"tauri\.localhost", re.I),
    re.compile(r"ipc\.localhost", re.I),
    re.compile(r"asset\.localhost", re.I),
)

UI_FRONTEND_DIST_MARKER = "frontend/dist"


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


def _is_ui_bundle_path(path: Path, tree_root: Path) -> bool:
    try:
        rel = path.relative_to(tree_root).as_posix()
    except ValueError:
        return False
    normalized = f"/{rel}/"
    return f"/{UI_FRONTEND_DIST_MARKER}/" in normalized or rel.startswith(f"{UI_FRONTEND_DIST_MARKER}/")


def _ui_allowlisted(text: str, match: re.Match[str]) -> bool:
    start = max(0, match.start() - 40)
    end = min(len(text), match.end() + 40)
    window = text[start:end]
    if any(pattern.search(window) for pattern in UI_FRAMEWORK_ALLOWLIST):
        return True
    return any(pattern.search(window) for pattern in UI_EMBEDDED_SHELL_ALLOWLIST)


def _ui_benign_http_url(text: str, match: re.Match[str]) -> bool:
    snippet = text[match.start() : match.start() + 96]
    for prefix in ("http://www.w3.org/", "http://hostname/", "http://hostname"):
        if snippet.startswith(prefix):
            return True
    return _ui_allowlisted(text, match)


def _scan_file_ui_strict(path: Path, rel: Path | str) -> ScanResult:
    result = ScanResult(ok=True)
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError as exc:
        result.errors.append(f"{rel}: read error {exc}")
        result.ok = False
        return result

    for label, pattern in UI_STRICT_FORBIDDEN_PATTERNS:
        match = pattern.search(text)
        if match and not _ui_allowlisted(text, match):
            hit = f"{rel}: forbidden {label}"
            result.forbidden_hits.append(hit)
            result.errors.append(hit)

    for match in re.finditer(r"\blocalhost\b", text, re.I):
        if not _ui_allowlisted(text, match):
            hit = f"{rel}: forbidden localhost"
            result.forbidden_hits.append(hit)
            result.errors.append(hit)
            break

    for match in re.finditer(r"http://", text, re.I):
        if _ui_benign_http_url(text, match):
            continue
        hit = f"{rel}: forbidden http_url"
        result.forbidden_hits.append(hit)
        result.errors.append(hit)
        break

    result.ok = not result.errors
    return result


def scan_ui_bundle_strict(root: Path) -> ScanResult:
    """Strict dev-transport scan for static UI export trees (frontend/dist)."""
    result = ScanResult(ok=True)
    if not root.is_dir():
        result.errors.append(f"UI bundle root missing: {root}")
        result.ok = False
        return result

    for path in sorted(root.rglob("*")):
        if not _should_scan_file(path):
            continue
        rel = path.relative_to(root)
        partial = _scan_file_ui_strict(path, rel)
        result.merge(partial)

    return result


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
            rel = path.relative_to(root) if path.is_relative_to(root) else path
            if patterns is None and _is_ui_bundle_path(path, root):
                partial = _scan_file_ui_strict(path, rel)
                result.merge(partial)
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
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
