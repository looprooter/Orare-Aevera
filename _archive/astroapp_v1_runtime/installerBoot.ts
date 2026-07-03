/**
 * Installer Boot Specification (Declarative Only) — Phase 8.
 * ARCHIVED — Crystallization Phase 01. See README.md.
 */

import { DISTRIBUTION_RUNTIME, detectPlatform, getPlatformBundleConfig } from "@/platform/runtimeEntry";

export const INSTALLER_BOOT = {
  update_channel_version: "1.0.0",
  engine_contract_version: "v1",
  release_model: "immutable_artifact_chain" as const,
  update_strategy: "append_only_versions" as const,
};

export const INSTALLER_BOOT_SEQUENCE = [
  "load_distribution_lock",
  "verify_sha256_integrity",
  "load_release_certificate",
  "load_version_registry",
  "resolve_active_release",
  "load_wasm_bundle",
  "initialize_engine_transport",
  "expose_query_only",
] as const;

export type InstallerBootContext = {
  platform: ReturnType<typeof detectPlatform>;
  bundle: ReturnType<typeof getPlatformBundleConfig>;
  release: typeof DISTRIBUTION_RUNTIME;
  boot: typeof INSTALLER_BOOT;
  sequence: typeof INSTALLER_BOOT_SEQUENCE;
  attestation?: {
    active_release?: string;
    wasm_bundle_hash?: string;
    certificate_hash?: string;
    distribution_hash?: string;
  };
};

export function resolveInstallerBoot(): InstallerBootContext {
  return {
    platform: detectPlatform(),
    bundle: getPlatformBundleConfig(),
    release: DISTRIBUTION_RUNTIME,
    boot: INSTALLER_BOOT,
    sequence: INSTALLER_BOOT_SEQUENCE,
    attestation: {
      active_release: DISTRIBUTION_RUNTIME.release_version,
      wasm_bundle_hash: undefined,
      certificate_hash: undefined,
      distribution_hash: undefined,
    },
  };
}

export function assertInstallerSelectOnly(operation: string): boolean {
  const forbidden = [
    "modify_engine_logic",
    "modify_transport_logic",
    "compute_cosmology",
    "compute_calendar",
    "resolve_time",
    "generate_golden_data",
    "patch_runtime",
  ];
  return !forbidden.includes(operation);
}
