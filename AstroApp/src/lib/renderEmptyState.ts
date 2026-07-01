/**
 * UI empty-state helper — render only; never infer engine data.
 */

export const UNRESOLVED_CONTRACT_STATE = "UNRESOLVED_CONTRACT_STATE";

export type UnresolvedErrorDetails = {
  op: string;
  params: Record<string, unknown>;
  reason_code: string;
  missing_fields: string[];
  wire_key?: string;
};

export class UnresolvedContractError extends Error {
  readonly details: UnresolvedErrorDetails;

  constructor(details: UnresolvedErrorDetails) {
    super(UNRESOLVED_CONTRACT_STATE);
    this.name = "UnresolvedContractError";
    this.details = details;
  }
}

export function isUnresolvedEngineError(message: string | null | undefined): boolean {
  if (!message) return false;
  return message === UNRESOLVED_CONTRACT_STATE || message.includes(UNRESOLVED_CONTRACT_STATE);
}

export function isUnresolvedContractError(error: unknown): error is UnresolvedContractError {
  return error instanceof UnresolvedContractError;
}

/** DEV-only structured log for UNRESOLVED envelopes (no runtime behavior change). */
export function logUnresolvedDetails(details: UnresolvedErrorDetails): void {
  if (process.env.EXPO_PUBLIC_WASM_ENGINE_DEBUG !== "1") {
    return;
  }
  console.info("[engine-unresolved]", details);
}

/** Presentation-only label when engine returns unresolved or transport error. */
export function renderEmptyState(message?: string | null): string {
  if (isUnresolvedEngineError(message)) {
    return "Engine state unavailable";
  }
  return message?.trim() || "No data";
}

/**
 * Presentation guard — never substitute engine data client-side.
 * Returns null when the engine response is unresolved or absent.
 */
export function guardEnginePresentation<T>(
  data: T | null | undefined,
  error: unknown,
): T | null {
  if (error != null) {
    if (isUnresolvedContractError(error)) {
      logUnresolvedDetails(error.details);
    }
    return null;
  }
  return data ?? null;
}
