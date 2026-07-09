/**
 * Backend registry — single owner of named runtime backend identity (Phase R-3C).
 */

import { calendarBackend } from "@/engine/runtime/backends/calendarBackend";
import { cosmologyBackend } from "@/engine/runtime/backends/cosmologyBackend";
import {
  BackendRegistry,
  getDefaultBackendRegistryRef,
  setDefaultBackendRegistryRef,
} from "@/engine/runtime/backendRegistryCore";

export type { BackendAdapter, BackendId } from "@/engine/runtime/backendRegistryCore";
export { BackendRegistry } from "@/engine/runtime/backendRegistryCore";

export function createDefaultBackendRegistry(): BackendRegistry {
  const registry = new BackendRegistry();
  registry.register(calendarBackend);
  registry.register(cosmologyBackend);
  return registry;
}

/** Shared production registry — calendar + cosmology backends. */
export function getBackendRegistry(): BackendRegistry {
  let registry = getDefaultBackendRegistryRef();
  if (!registry) {
    registry = createDefaultBackendRegistry();
    setDefaultBackendRegistryRef(registry);
  }
  return registry;
}

/** Test hook — replace or clear the default registry. */
export function resetBackendRegistryForTests(registry?: BackendRegistry | null): void {
  setDefaultBackendRegistryRef(registry ?? null);
}
