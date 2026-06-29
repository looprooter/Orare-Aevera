#!/usr/bin/env python3
"""
Phase 27D — GitHub release publish pipeline.

Validates sealed certification, then optionally tags, pushes, and creates a GitHub release.
Default mode is validate-only (no git push, no GitHub API calls).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.artifact_contract import validate_release_bundle
from release.certification import certify
from release.constants import product_release_version, release_tree_root


@dataclass
class PublishVerdict:
    ready_for_github_push: bool
    ready_for_tagging: bool
    blockers: list[str] = field(default_factory=list)
    certification_record: dict | None = None


RELEASE_ASSETS = (
    "engine.wasm",
    "manifest.json",
    "release_certification.json",
    "reproducibility_lock.json",
    "installers/installer_seal.json",
)


def _load_certification() -> dict:
    cert_path = ROOT / "dist" / "release" / "release_certification.json"
    if not cert_path.is_file():
        raise FileNotFoundError(f"missing {cert_path.relative_to(ROOT)}")
    return json.loads(cert_path.read_text(encoding="utf-8"))


def validate_publish_readiness(*, sealed: bool = True) -> PublishVerdict:
    blockers: list[str] = []
    try:
        record = _load_certification()
    except FileNotFoundError as exc:
        return PublishVerdict(False, False, [str(exc)])

    if record.get("dry_run"):
        blockers.append("certification is dry_run — run sealed build first")
    if not record.get("certified"):
        blockers.append("certified != true")
    if sealed and not record.get("sealed_build"):
        blockers.append("sealed_build flag missing on certification record")
    if record.get("publish_status") != "ready_for_github_push":
        blockers.append(
            f"publish_status must be ready_for_github_push (got {record.get('publish_status')!r})"
        )

    release_root = release_tree_root(record.get("version") or product_release_version())
    contract = validate_release_bundle(release_root, sealed=sealed)
    if not contract.ok:
        blockers.extend(contract.errors)

    for rel in RELEASE_ASSETS:
        if not (release_root / rel).is_file():
            blockers.append(f"missing release asset: {rel}")

    ready = not blockers
    return PublishVerdict(
        ready_for_github_push=ready,
        ready_for_tagging=ready,
        blockers=blockers,
        certification_record=record,
    )


def _run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
    if check and proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or "").strip()
        raise subprocess.CalledProcessError(proc.returncode, cmd, output=msg)
    if proc.stdout:
        print(proc.stdout.rstrip())
    if proc.stderr:
        print(proc.stderr.rstrip(), file=sys.stderr)
    return proc


def publish_github_release(*, tag: str, execute: bool) -> int:
    verdict = validate_publish_readiness(sealed=True)
    print("=== Phase 27D — GitHub Release Publish ===\n")
    print(f"READY_FOR_GITHUB_PUSH: {str(verdict.ready_for_github_push).upper()}")
    print(f"READY_FOR_TAGGING: {str(verdict.ready_for_tagging).upper()}")

    if verdict.blockers:
        print("\nBlockers:")
        for item in verdict.blockers:
            print(f"  - {item}")
        print("\nGITHUB_RELEASE_PUBLISH: FAIL", file=sys.stderr)
        return 1

    version = verdict.certification_record["version"] if verdict.certification_record else product_release_version()
    release_root = release_tree_root(version)

    if not execute:
        print("\nValidate-only mode (pass --execute to tag, push, and create GitHub release).")
        print(f"Release tree: {release_root.relative_to(ROOT)}")
        print("Assets ready:", ", ".join(RELEASE_ASSETS))
        print("\nGITHUB_RELEASE_PUBLISH: READY")
        return 0

    _run(["git", "tag", tag], check=True)
    _run(["git", "push", "origin", tag], check=True)

    asset_paths = [release_root / rel for rel in RELEASE_ASSETS]
    gh_cmd = [
        "gh",
        "release",
        "create",
        tag,
        "--title",
        f"Orae Aevara {tag.lstrip('v')}",
        "--notes-file",
        str(ROOT / "dist" / "release" / "RELEASE_REPORT.md"),
    ]
    for asset in asset_paths:
        gh_cmd.extend(["--attach", str(asset)])

    _run(gh_cmd, check=True)
    print("\nGITHUB_RELEASE_PUBLISH: PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and publish Orae Aevara GitHub release")
    parser.add_argument("--tag", default=f"v{product_release_version()}", help="Git tag (default: v<version>)")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Perform git tag/push and gh release create (default: validate only)",
    )
    parser.add_argument(
        "--recertify",
        action="store_true",
        help="Re-run certification before validate (requires existing sealed tree)",
    )
    args = parser.parse_args()

    if args.recertify:
        outcome = certify(sealed_build=True, include_wasm_parity=True)
        if not outcome.certified:
            print("Recertification failed", file=sys.stderr)
            return 1

    try:
        return publish_github_release(tag=args.tag, execute=args.execute)
    except subprocess.CalledProcessError as exc:
        print(f"\nGITHUB_RELEASE_PUBLISH: FAIL (exit {exc.returncode})", file=sys.stderr)
        if exc.output:
            print(exc.output, file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:  # noqa: BLE001
        print(f"\nGITHUB_RELEASE_PUBLISH: FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
