import { isOfflineRuntime } from "@/config/runtimeMode";

/**
 * Phase 26C P0 — legacy embedded transport removed.
 * Production (mobile + desktop) uses wasmMobileRuntime only.
 */

export function createEmbeddedEngine(): never {
  if (!isOfflineRuntime()) {
    throw new Error("createEmbeddedEngine() is offline-only — use dev or WASM runtime");
  }
  throw new Error(
    "Embedded engine transport removed (Phase 26C P0). Use createWasmMobileEngine() for production.",
  );
}
