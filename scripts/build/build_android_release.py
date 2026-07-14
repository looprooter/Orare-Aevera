#!/usr/bin/env python3
"""BUILD_GRAPH.platform.android — Phase C scaffolding.

Registers certified Android application_package metadata for already-built
APK/AAB inputs. Does not compile, sign, or publish.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from buildlib.platform_mobile import (  # noqa: E402
    MobilePlatformArtifactError,
    register_android_application_package,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Register Android platform artifact metadata (Phase C scaffolding). "
            "Does not build APKs/AABs or call Release Engineering."
        )
    )
    parser.add_argument("--apk", type=Path, help="Existing APK to register")
    parser.add_argument("--aab", type=Path, help="Existing AAB to register")
    parser.add_argument(
        "--architecture",
        default="arm64",
        help="Architecture label (default: arm64)",
    )
    args = parser.parse_args(argv)

    if args.apk is None and args.aab is None:
        parser.error(
            "Phase C scaffolding requires --apk and/or --aab. "
            "Native Android compilation is out of scope for this phase."
        )

    try:
        record = register_android_application_package(
            apk=args.apk,
            aab=args.aab,
            architecture=args.architecture,
        )
    except MobilePlatformArtifactError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("ANDROID_PLATFORM_ARTIFACT_OK")
    print(f"role={record.role}")
    print(f"path={record.path}")
    print(f"manifest_sha256={record.manifest_sha256}")
    print(
        "NOTE: Phase C scaffolding only — no Play Store upload, no signing ceremony"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
