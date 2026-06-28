/**
 * API client facade (Phase 25.C5).
 * Dev mode: HTTP via @/engine/devTransport.
 * WASM / release: local engine only — no HTTP fallback.
 */

import { isDevRuntime, isOfflineRuntime } from "@/config/runtimeMode";

function assertNoHttpClientInOfflineMode(exportName: string): void {
  if (isOfflineRuntime()) {
    throw new Error(
      `${exportName} is unavailable in offline runtime — use @/engine (WASM / embedded).`,
    );
  }
}

export async function getObservatory(t?: number) {
  const { getEngine } = await import("@/engine/core");
  return getEngine().getObservatory(t);
}

export async function getCalendar() {
  const { getEngine } = await import("@/engine/core");
  return getEngine().getCalendar();
}

export async function getHealth() {
  const { getEngine } = await import("@/engine/core");
  return getEngine().getHealth();
}

export async function getCosmologyLive(t?: number) {
  const { getEngine } = await import("@/engine/core");
  return getEngine().getCosmologyLive(t);
}

export async function apiGet<T>(op: string, params?: Record<string, unknown>): Promise<T> {
  const { getEngine } = await import("@/engine/core");
  return getEngine().apiGet<T>(op, params);
}

export function getApiBaseUrl(): string {
  assertNoHttpClientInOfflineMode("getApiBaseUrl");
  if (!isDevRuntime()) {
    throw new Error("getApiBaseUrl() is dev-mode only");
  }
  return require("@/config/endpoints").getApiBaseUrl();
}

export async function getCachedResponse<T>(_key: string): Promise<T | undefined> {
  assertNoHttpClientInOfflineMode("getCachedResponse");
  const { getCachedResponse: devCache } = await import("@/engine/devTransport");
  return devCache<T>(_key as "health");
}
