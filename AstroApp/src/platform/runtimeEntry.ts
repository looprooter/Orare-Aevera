/**
 * ACTIVE RUNTIME ENTRY POINT (AUTHORITATIVE)
 *
 * This file defines the ONLY live execution path.
 *
 * All installer boot specs, CI artifacts, and transport simulations
 * must conform to this runtime chain:
 *
 * runtimeEntry.ts
 *   → wasmMobileRuntime.ts
 *     → wasmLoader.ts
 *       → wasmEngineCore.ts
 *
 * No other boot model is executed.
 *
 * Installer specification models (installerBoot.ts) and reference transports
 * (platform/transports/*) are not part of production runtime.
 * Hash, certificate, and distribution lock validation is build-time only (CI).
 */

import { Platform } from "react-native";

import { getEngine } from "@/engine/core";
import type { EngineTransport } from "@/engine/types";

export type PlatformId = "ios" | "android" | "desktop" | "web";

/** Shipping map mirror — must match contract/distribution/aevaran_distribution_manifest.json */
const PLATFORM_ENGINE_MODE: Record<PlatformId, "WASM_TRANSPORT"> = {
  ios: "WASM_TRANSPORT",
  android: "WASM_TRANSPORT",
  desktop: "WASM_TRANSPORT",
  web: "WASM_TRANSPORT",
};

export const DISTRIBUTION_RUNTIME = {
  /** Build-time / presentation constants — not loaded from certificate at runtime. */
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

/** Certified transport — forwards op + params without reinterpretation. */
export function getRuntimeTransport(): EngineTransport {
  if (!transportInstance) {
    const engine = getEngine();
    transportInstance = {
      query: (op, params) => engine.apiGet(op, params ?? {}),
    };
  }
  return transportInstance;
}

/** Contract query entry — sole allowed engine access from platform layer. */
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
