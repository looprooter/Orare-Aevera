/**
 * Operation dispatcher — pure routing authority (Phase R-3D).
 *
 * Answers which backend (or synthetic route) owns an operation.
 * Does not initialize, execute, or validate backends.
 */

import type { BackendId } from "@/engine/runtime/backends/types";
import {
  isCalendarOperation,
  isCosmologyOperation,
  resolveOperationRoute,
  type DispatchRoute,
  type SyntheticRoute,
} from "@/engine/runtime/routes";

export type { DispatchRoute, SyntheticRoute } from "@/engine/runtime/routes";
export { isCalendarOperation, isCosmologyOperation, resolveOperationRoute } from "@/engine/runtime/routes";

export function resolveBackendForOperation(op: string): DispatchRoute {
  return resolveOperationRoute(op);
}

export function isSyntheticRoute(route: DispatchRoute): route is SyntheticRoute {
  return route === "health";
}

export function isBackendRoute(route: DispatchRoute): route is BackendId {
  return route === "calendar" || route === "cosmology";
}

/** Stateless dispatcher — single routing entry for R-3E kernel integration. */
export const operationDispatcher = {
  resolve: resolveBackendForOperation,
  isCosmologyOperation,
  isCalendarOperation,
} as const;
