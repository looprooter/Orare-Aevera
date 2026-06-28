import { isOfflineRuntime } from "@/config/runtimeMode";

/**
 * Phase 25.2 / 26B — offline transport firewall.
 * Production runtimes use WASM only. HTTP is forbidden outside dev mode.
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
      "Offline runtime forbids HTTP transport. Use bundled WASM engine only.",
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

export function assertNativeBridgeOnly(_hasBridge: boolean, platform: string): void {
  if (isOfflineRuntime()) {
    throw new Error(
      `Release ${platform} must use bundled WASM engine (Phase 26B). Native Python bridge removed.`,
    );
  }
}
