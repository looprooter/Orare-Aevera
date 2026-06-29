/**
 * Release-build stub — replaces endpoints.ts via Metro alias (Phase 27C.5).
 */

export { getRuntimeMode, isWasmRuntime } from "@/config/runtimeMode";

export const API_PATHS = {
  health: "/health",
  cosmologyLive: "/cosmology/live",
  calendarNow: "/calendar/now",
} as const;

export function getApiBaseUrl(): string {
  throw new Error("HTTP API base URL is not available in release builds");
}
