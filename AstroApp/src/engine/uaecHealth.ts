/**
 * UAEC browser health — WASM-native capability probe (Crystallization Phase 03).
 *
 * Browser shells do not require a host engine bridge. Health reflects artifact
 * resolution and WASM load success, not host-backed execution.
 */

import { Platform } from "react-native";

import { getArtifactPolicyState } from "@/engine/policy/artifactPolicy";
import { resolveEngineArtifacts } from "@/engine/resolveEngineArtifacts";
import type { HealthResponse } from "@/engine/types";
import { loadWasmEngine } from "@/engine/wasmLoader";

export function isUaecBrowserShell(): boolean {
  if (Platform.OS !== "web") {
    return false;
  }
  if (typeof window === "undefined") {
    return false;
  }
  if (typeof process !== "undefined" && process.versions?.node) {
    return false;
  }
  const host = window.location?.hostname ?? "";
  if (host === "tauri.localhost" || host === "ipc.localhost") {
    return false;
  }
  if (typeof (window as Window & { __TAURI__?: unknown }).__TAURI__ !== "undefined") {
    return false;
  }
  return true;
}

/** Health for static web / Expo web after UAEC artifacts and WASM are ready. */
export async function getUaecBrowserHealth(): Promise<HealthResponse> {
  await resolveEngineArtifacts();
  await loadWasmEngine();

  const { mode } = getArtifactPolicyState();

  return {
    status: "ok",
    mode: "wasm",
    runtime: "uaec-browser",
    engine: "active",
    host_dependency: "none",
    diagnostics: {
      wasm: "loaded",
      artifact_policy: mode,
      engine_bridge: "not_required",
    },
  };
}
