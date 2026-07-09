/**
 * Runtime kernel state machine — Phase R-3E lifecycle authority.
 */

export type RuntimeState =
  | "uninitialized"
  | "initializing"
  | "ready"
  | "failed"
  | "shutdown";
