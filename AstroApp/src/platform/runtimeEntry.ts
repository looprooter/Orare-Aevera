/**
 * ACTIVE RUNTIME ENTRY POINT (AUTHORITATIVE)
 *
 * Crystallization Core — sole Oracle execution path:
 *
 * runtimeEntry.queryEngine(op, params)
 *   → engine/core → wasmMobileRuntime → wasmLoader → resolveEngineArtifacts
 *       → artifactPolicy → wasmEngineCore
 *
 * Runtime depends on artifact self-integrity (release.lock + UAEC) in release mode.
 * Launcher verification is distribution-layer enforcement; not duplicated here.
 */

import { Platform } from "react-native";

import { isReleaseRuntime } from "@/config/runtimeMode";
import { setArtifactPolicyMode } from "@/engine/policy/artifactPolicy";
import { getEngine } from "@/engine/core";
import type { EngineTransport } from "@/engine/types";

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

let transportInstance: EngineTransport | null = null;

/** WASM transport — forwards op + params without reinterpretation. */
export function getRuntimeTransport(): EngineTransport {
  if (!transportInstance) {
    const engine = getEngine();
    transportInstance = {
      query: (op, params) => engine.apiGet(op, params ?? {}),
    };
  }
  return transportInstance;
}

/** Contract query entry — sole allowed engine access from application layer. */
export function queryEngine<T>(
  op: string,
  params: Record<string, unknown> = {},
): Promise<T> {
  return getRuntimeTransport().query<T>(op, params);
}

/** Reset transport singleton (tests only). */
export function resetRuntimeTransportForTests(): void {
  transportInstance = null;
}
