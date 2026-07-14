#!/usr/bin/env python3
"""BUILD_GRAPH Phase D — produce native platform artifacts.

Host-gated:
  - On Windows: compile/stage Tauri PE → windows.desktop_shell
  - On Linux: compile/stage Tauri ELF → linux.desktop_shell
  - On macOS: compile/stage Tauri .app → macos.application_bundle

Mobile packages are registered from Expo/EAS outputs or --apk/--ipa flags.
This CLI never rebuilds science and never creates REL packages.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from buildlib.platform_artifacts import PlatformArtifactError  # noqa: E402
from buildlib.platform_native import (  # noqa: E402
    NativePlatformError,
    host_require_flags,
    phase_d_status_table,
    produce_native_platform_artifacts,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Phase D native platform artifact production. "
            "Compiles host desktop shell when possible, emits platform_artifacts, "
            "registers mobile packages when sources exist."
        )
    )
    parser.add_argument(
        "--no-compile",
        action="store_true",
        help="Skip Tauri compile; emit from existing/injected sources only",
    )
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help="Refuse Tauri rebuild; require an existing release binary",
    )
    parser.add_argument("--skip-npm", action="store_true")
    parser.add_argument("--desktop-only", action="store_true")
    parser.add_argument("--require-android", action="store_true")
    parser.add_argument("--require-ios", action="store_true")
    parser.add_argument("--android-apk", type=Path)
    parser.add_argument("--android-aab", type=Path)
    parser.add_argument("--ios-app", type=Path)
    parser.add_argument("--ios-ipa", type=Path)
    parser.add_argument("--windows-source", type=Path)
    parser.add_argument("--linux-source", type=Path)
    parser.add_argument("--macos-source", type=Path)
    parser.add_argument(
        "--status",
        action="store_true",
        help="Print Phase D status table and exit (no compile/emit)",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON for --status")
    args = parser.parse_args(argv)

    if args.status:
        rows = phase_d_status_table()
        if args.json:
            print(json.dumps({"platforms": rows}, indent=2))
        else:
            flags = host_require_flags()
            print(f"host={sys.platform} requires={flags.as_kwargs()}")
            for row in rows:
                mark = "OK" if row["present"] else "MISSING"
                print(
                    f"  [{mark}] {row['platform']}.{row['kind']} "
                    f"format={row['native_format'] or '-'} "
                    f"sha={row['sha256'] or '-'}"
                )
        return 0

    try:
        result = produce_native_platform_artifacts(
            compile_host_desktop=not args.no_compile,
            include_mobile=not args.desktop_only,
            stage_only=args.stage_only,
            skip_npm=args.skip_npm,
            require_android=args.require_android,
            require_ios=args.require_ios,
            android_apk=args.android_apk,
            android_aab=args.android_aab,
            ios_app=args.ios_app,
            ios_ipa=args.ios_ipa,
            windows_source=args.windows_source,
            linux_source=args.linux_source,
            macos_source=args.macos_source,
        )
    except (NativePlatformError, PlatformArtifactError, FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("PHASE_D_NATIVE_OK")
    print(f"host_os={result.host_os}")
    print(f"host_architecture={result.host_architecture}")
    print(f"compiled_desktop={result.compiled_desktop}")
    print(f"roles={','.join(result.roles) or 'none'}")
    print(f"runtime_bundle_sha256={result.runtime_bundle_sha256}")
    print(f"index={result.emission.index_path}")
    for note in result.notes:
        print(f"note: {note}")
    print(
        "NOTE: Phase D proves native artifacts can exist and bind Runtime Bundle. "
        "Signing / store delivery remain Phase F."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
