/**
 * Frozen operation routing rules (Phase R-3D).
 *
 * Classification only — no backend lookup or execution.
 */

import type { BackendId } from "@/engine/runtime/backends/types";

/** Routes that bypass BackendRegistry (handled by transport / future kernel). */
export type SyntheticRoute = "health";

export type DispatchRoute = BackendId | SyntheticRoute;

export function isCosmologyOperation(op: string): boolean {
  return op.startsWith("cosmology") || op === "state.query";
}

export function isCalendarOperation(op: string): boolean {
  return op.startsWith("calendar") || op === "validation.snapshot";
}

/**
 * Deterministic route for a contract operation — mirrors pre-R-3D engineTransport rules.
 *
 * R-3 freeze note (compatibility mode A): unknown operations default to `calendar`.
 * Pre-R-3D WASM path treated all non-cosmology ops as calendar; preserving that
 * behavior. Alternative B (explicit unsupported-operation errors) is deferred.
 */
export function resolveOperationRoute(op: string): DispatchRoute {
  if (op === "health") {
    return "health";
  }
  if (isCosmologyOperation(op)) {
    return "cosmology";
  }
  return "calendar";
}
