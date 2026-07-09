/**
 * UAEC browser health — projects RuntimeKernel health (Phase R-4C).
 *
 * Browser shells do not require a host engine bridge. Health reflects kernel
 * operational truth, not direct WASM probing.
 */

import { Platform } from "react-native";

import { getRuntimeKernel, projectUaecHealth } from "@/engine/runtime/public";
import type { HealthResponse } from "@/engine/types";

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

/** Health for static web / Expo web — projected from RuntimeKernel.health(). */
export async function getUaecBrowserHealth(): Promise<HealthResponse> {
  const health = await getRuntimeKernel().health();
  return projectUaecHealth(health);
}
