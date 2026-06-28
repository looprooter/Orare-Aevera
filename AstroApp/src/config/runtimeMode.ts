import Constants from "expo-constants";

export type RuntimeMode = "dev" | "release";

/**
 * Product runtime mode (Phase 25.1).
 * - dev: FastAPI HTTP client allowed (local debugging, Expo Go, emulator)
 * - release: embedded engine only — no HTTP, no EXPO_PUBLIC_API_URL
 */
export function getRuntimeMode(): RuntimeMode {
  const extra = Constants.expoConfig?.extra as { runtimeMode?: string } | undefined;
  const env = process.env.EXPO_PUBLIC_RUNTIME_MODE ?? extra?.runtimeMode;
  if (env === "release" || env === "dev") return env;
  return __DEV__ ? "dev" : "release";
}

export function isDevRuntime(): boolean {
  return getRuntimeMode() === "dev";
}

export function isReleaseRuntime(): boolean {
  return getRuntimeMode() === "release";
}
