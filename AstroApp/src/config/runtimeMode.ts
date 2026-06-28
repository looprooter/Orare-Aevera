import Constants from "expo-constants";

export type RuntimeMode = "dev" | "release" | "wasm";

/**
 * Product runtime mode (Phase 25.1 / 25.C5).
 * - dev: FastAPI HTTP client (local debugging)
 * - release: embedded native bridge (Tauri / legacy Android Python)
 * - wasm: bundled engine.wasm only — fully offline mobile host
 */
export function getRuntimeMode(): RuntimeMode {
  const extra = Constants.expoConfig?.extra as { runtimeMode?: string } | undefined;
  const env = process.env.EXPO_PUBLIC_RUNTIME_MODE ?? extra?.runtimeMode;
  if (env === "wasm" || env === "release" || env === "dev") return env;
  return __DEV__ ? "dev" : "wasm";
}

export function isDevRuntime(): boolean {
  return getRuntimeMode() === "dev";
}

export function isReleaseRuntime(): boolean {
  return getRuntimeMode() === "release";
}

export function isWasmRuntime(): boolean {
  return getRuntimeMode() === "wasm";
}

/** True for production offline runtimes (no HTTP backend). */
export function isOfflineRuntime(): boolean {
  const mode = getRuntimeMode();
  return mode === "wasm" || mode === "release";
}
