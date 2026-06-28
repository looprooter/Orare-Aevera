import Constants from "expo-constants";
import { Platform } from "react-native";

import { getRuntimeMode, isDevRuntime, isOfflineRuntime, isWasmRuntime } from "@/config/runtimeMode";

/** Canonical API route paths — DEV MODE ONLY (FastAPI). */
export const API_PATHS = {
  health: "/health",
  cosmologyLive: "/cosmology/live",
  calendarNow: "/calendar/now",
} as const;

/**
 * FastAPI base URL — **dev mode only**.
 * WASM and release builds must not call this.
 */
export function getApiBaseUrl(): string {
  if (isOfflineRuntime()) {
    throw new Error(
      `getApiBaseUrl() is disabled in ${isWasmRuntimeLabel()} mode (local engine only)`,
    );
  }

  if (!isDevRuntime()) {
    throw new Error("getApiBaseUrl() is disabled outside dev mode");
  }

  const extra = Constants.expoConfig?.extra as
    | { apiUrl?: string | null; cosmicApiUrl?: string | null }
    | undefined;

  const configured =
    process.env.EXPO_PUBLIC_API_URL ??
    process.env.EXPO_PUBLIC_COSMIC_API_URL ??
    extra?.apiUrl ??
    extra?.cosmicApiUrl;

  if (configured && typeof configured === "string" && configured.trim()) {
    return configured.trim().replace(/\/$/, "");
  }

  if (Platform.OS === "android") return "http://10.0.2.2:8000";
  return "http://localhost:8000";
}

export { getRuntimeMode, isWasmRuntime };

function isWasmRuntimeLabel(): string {
  return isWasmRuntime() ? "wasm" : "release";
}
