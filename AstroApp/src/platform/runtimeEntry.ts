/**
 * Platform runtime entry — shell detection and distribution bootstrap (Phase R-5C).
 *
 * Execution is owned by the Application SDK:
 *   facade → RuntimeContractClient → RuntimeKernel.executeQuery()
 *
 * This module does not execute contract operations.
 */

import { Platform } from "react-native";

import { isReleaseRuntime } from "@/config/runtimeMode";
import { setArtifactPolicyMode } from "@/engine/policy/artifactPolicy";

if (isReleaseRuntime() && Platform.OS === "web") {
  setArtifactPolicyMode("STRICT");
}

export type PlatformId = "ios" | "android" | "desktop" | "web";

const PLATFORM_ENGINE_MODE: Record<PlatformId, "WASM_TRANSPORT"> = {
  ios: "WASM_TRANSPORT",
  android: "WASM_TRANSPORT",
  desktop: "WASM_TRANSPORT",
  web: "WASM_TRANSPORT",
};

export const DISTRIBUTION_RUNTIME = {
  distribution_version: "1.0.0",
  engine_contract_version: "v1",
  release_version: "1.0.0",
} as const;

function isTauriShell(): boolean {
  if (typeof window === "undefined") return false;
  const host = window.location?.hostname ?? "";
  return host === "tauri.localhost" || host === "ipc.localhost";
}

/** Detect current platform shell (presentation routing only). */
export function detectPlatform(): PlatformId {
  if (isTauriShell()) return "desktop";
  if (Platform.OS === "ios") return "ios";
  if (Platform.OS === "android") return "android";
  if (Platform.OS === "web") return "web";
  return "desktop";
}

/** Read-only bundle configuration for the active platform. */
export function getPlatformBundleConfig(): {
  platform: PlatformId;
  engine_mode: "WASM_TRANSPORT";
  entry: "AstroApp";
} {
  const platform = detectPlatform();
  return {
    platform,
    engine_mode: PLATFORM_ENGINE_MODE[platform],
    entry: "AstroApp",
  };
}
