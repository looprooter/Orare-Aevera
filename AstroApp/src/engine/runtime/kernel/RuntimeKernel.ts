/**
 * RuntimeKernel production singleton — Phase R-3E.
 */

import type { BackendRegistry } from "@/engine/runtime/backendRegistryCore";
import { getBackendRegistry } from "@/engine/runtime/backendRegistry";

import { RuntimeKernel } from "./RuntimeKernelCore";

export type RuntimeKernelOptions = {
  registry?: BackendRegistry;
};

let defaultKernel: RuntimeKernel | null = null;

export function createRuntimeKernel(options: RuntimeKernelOptions = {}): RuntimeKernel {
  return new RuntimeKernel(options.registry ?? getBackendRegistry());
}

/** Shared production kernel — calendar + cosmology lifecycle coordinator. */
export function getRuntimeKernel(): RuntimeKernel {
  if (!defaultKernel) {
    defaultKernel = createRuntimeKernel();
  }
  return defaultKernel;
}

/** Test hook — replace or clear the default kernel singleton. */
export function resetRuntimeKernelForTests(kernel?: RuntimeKernel | null): void {
  defaultKernel = kernel ?? null;
}

export { RuntimeKernel } from "./RuntimeKernelCore";
