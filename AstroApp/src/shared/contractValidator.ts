/**
 * Engine Contract v1 output validation (Phase 25.C5).
 * Shared by mobile WASM runtime and UI layers.
 */

export type EngineContractEnvelope<T = unknown> = {
  status: "ok" | "error";
  result: T;
  metadata: {
    engine_contract_version: string;
    engine_version?: string;
    deterministic_flag: boolean;
    artifact_version?: string;
  };
  ok?: boolean;
  error?: string;
};

export class ContractValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ContractValidationError";
  }
}

export function validateContractOutput(
  envelope: unknown,
): asserts envelope is EngineContractEnvelope {
  if (!envelope || typeof envelope !== "object") {
    throw new ContractValidationError("Engine output must be an object");
  }
  const body = envelope as EngineContractEnvelope;

  if (body.status !== "ok" && body.status !== "error") {
    throw new ContractValidationError(`Invalid status: ${String(body.status)}`);
  }

  if (!body.metadata || typeof body.metadata !== "object") {
    throw new ContractValidationError("Missing metadata object");
  }

  if (body.metadata.engine_contract_version !== "v1") {
    throw new ContractValidationError(
      `Invalid engine_contract_version: ${String(body.metadata.engine_contract_version)}`,
    );
  }

  if (body.metadata.deterministic_flag !== true) {
    throw new ContractValidationError("deterministic_flag must be true");
  }

  if (body.result === undefined || typeof body.result !== "object") {
    throw new ContractValidationError("result must be an object");
  }
}

export function parseContractEnvelope<T>(raw: string): EngineContractEnvelope<T> {
  const parsed = JSON.parse(raw) as EngineContractEnvelope<T>;
  validateContractOutput(parsed);
  return parsed;
}

/** Compact canonical JSON for cross-runtime parity checks. */
export function canonicalizeJson(value: unknown): string {
  return JSON.stringify(normalizeValue(value));
}

function normalizeValue(value: unknown): unknown {
  if (value === null || typeof value !== "object") {
    return value;
  }
  if (Array.isArray(value)) {
    return value.map(normalizeValue);
  }
  const obj = value as Record<string, unknown>;
  const keys = Object.keys(obj).sort();
  const out: Record<string, unknown> = {};
  for (const key of keys) {
    out[key] = normalizeValue(obj[key]);
  }
  return out;
}

export function contractRequestJson(
  op: string,
  params: Record<string, unknown> = {},
): string {
  return canonicalizeJson({ op, params });
}

/** Map Engine Contract v1 input to canonical bridge `{ op, params }`. */
export function normalizeContractInput(
  input: Record<string, unknown>,
): { op: string; params: Record<string, unknown> } {
  if (typeof input.operation === "string") {
    let op = input.operation;
    if (op === "state.query") {
      op = "cosmology.state";
    }
    const params: Record<string, unknown> = {
      ...(typeof input.context === "object" && input.context
        ? (input.context as Record<string, unknown>)
        : {}),
    };
    if (input.timestamp !== undefined && input.timestamp !== null) {
      params.t = input.timestamp;
    }
    return { op, params };
  }

  if (typeof input.op === "string") {
    return {
      op: input.op,
      params:
        typeof input.params === "object" && input.params
          ? (input.params as Record<string, unknown>)
          : {},
    };
  }

  throw new Error("Contract input must include operation or op");
}
