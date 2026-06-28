import { isOfflineRuntime, isReleaseRuntime } from "@/config/runtimeMode";

/**
 * Phase 25.2 — release-mode transport firewall.
 * Embedded/native bridge ONLY. HTTP is forbidden.
 */

export const RELEASE_FORBIDDEN_MODULES = [
  "api.server",
  "uvicorn",
  "fastapi",
  "requests",
] as const;

export function assertReleaseTransportAllowed(transport: "embedded" | "http" | "wasm"): void {
  if (isOfflineRuntime() && transport === "http") {
    throw new Error(
      "Offline runtime forbids HTTP transport. Use WASM or embedded engine only.",
    );
  }
}

export function assertReleaseNoNetworkFetch(caller: string): void {
  if (isOfflineRuntime()) {
    throw new Error(
      `${caller}: fetch/network is forbidden in offline runtime. Route through local WASM engine.`,
    );
  }
}

export function assertNativeBridgeOnly(hasBridge: boolean, platform: string): void {
  if (isReleaseRuntime() && !hasBridge) {
    throw new Error(
      `Release ${platform} requires native engine bridge (orae-engine / Tauri engine_query). ` +
        "WASM mode uses bundled engine.wasm instead.",
    );
  }
}
