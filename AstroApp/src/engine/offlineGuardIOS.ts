/**
 * iOS-specific offline enforcement (Phase 25.C7).
 * Release builds must use WASM-only engine — no HTTP fallback.
 */

import { Platform } from "react-native";

import { getRuntimeMode, isOfflineRuntime, isWasmRuntime } from "@/config/runtimeMode";
import {
  assertOfflineEnv,
  installOfflineFetchGuard,
  OFFLINE_VIOLATION,
} from "@/engine/offlineGuardCore";

let iosGuardInstalled = false;

export function enforceIOSOfflineRuntime(caller = "ios-runtime"): void {
  if (Platform.OS !== "ios") {
    return;
  }
  if (!isOfflineRuntime()) {
    return;
  }

  assertOfflineEnv(caller);

  if (!isWasmRuntime()) {
    throw new Error(
      `${OFFLINE_VIOLATION}: iOS release builds require WASM-only runtime (got ${getRuntimeMode()})`,
    );
  }

  installOfflineFetchGuard();
  iosGuardInstalled = true;
}

export function isIOSOfflineGuardInstalled(): boolean {
  return iosGuardInstalled;
}

export function resetIOSOfflineGuardForTests(): void {
  iosGuardInstalled = false;
}
