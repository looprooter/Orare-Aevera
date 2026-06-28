/**
 * Release / WASM offline enforcement (Phase 25.C5).
 * React Native wrapper over offlineGuardCore.
 */

import { getRuntimeMode, isOfflineRuntime } from "@/config/runtimeMode";

export {
  getOfflineViolationMessage,
  installOfflineFetchGuard,
  uninstallOfflineFetchGuardForTests,
} from "@/engine/offlineGuardCore";

export function assertOfflineMode(caller = "runtime"): void {
  if (!isOfflineRuntime()) {
    return;
  }
  if (typeof process !== "undefined") {
    const apiUrl = process.env.EXPO_PUBLIC_API_URL ?? process.env.EXPO_PUBLIC_COSMIC_API_URL;
    if (apiUrl) {
      throw new Error(
        `Offline runtime violation: ${caller} detected EXPO_PUBLIC_API_URL in ${getRuntimeMode()} mode`,
      );
    }
  }
}
