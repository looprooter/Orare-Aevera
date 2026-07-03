/** Phase CLEAN-11 — hard failure when runtime execution roots or artifacts are ambiguous. */

export const RUNTIME_DETERMINISM_ERROR = "RUNTIME_DETERMINISM_ERROR";

export class RuntimeDeterminismError extends Error {
  readonly code = RUNTIME_DETERMINISM_ERROR;

  constructor(message: string) {
    super(message);
    this.name = "RuntimeDeterminismError";
  }
}
