/**
 * Release-build stub — replaces devTransport.ts via Metro alias.
 * Must not contain dev HTTP transport strings (Phase 27C.5).
 */

import type { EngineFacade } from "@/engine/types";

export type DevCacheKey = "health" | "observatory" | "calendar" | "cosmologyLive";

export function getCachedResponse<T>(_key: DevCacheKey): T | undefined {
  return undefined;
}

export function createDevEngine(): EngineFacade {
  throw new Error("Dev HTTP engine is not bundled in release builds");
}
