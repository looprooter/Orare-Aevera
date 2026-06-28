import { isReleaseRuntime } from "@/config/runtimeMode";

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

export function assertReleaseTransportAllowed(transport: "embedded" | "http"): void {
  if (isReleaseRuntime() && transport === "http") {
    throw new Error(
      "Release mode forbids HTTP transport. Use embedded engine bridge only (engine.query).",
    );
  }
}

export function assertReleaseNoNetworkFetch(caller: string): void {
  if (isReleaseRuntime()) {
    throw new Error(
      `${caller}: fetch/network is forbidden in release mode. Route through embedded engine.`,
    );
  }
}

export function assertNativeBridgeOnly(hasBridge: boolean, platform: string): void {
  if (isReleaseRuntime() && !hasBridge) {
    throw new Error(
      `Release ${platform} requires native engine bridge (orae-engine / Tauri engine_query). ` +
        "No HTTP fallback is permitted.",
    );
  }
}
