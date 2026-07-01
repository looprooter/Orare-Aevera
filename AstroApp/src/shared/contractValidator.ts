/**
 * Engine Contract v1 envelope parsing (transport layer only).
 * Contract authority: engine/contract_v1.py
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
  error_details?: {
    op: string;
    params: Record<string, unknown>;
    reason_code: string;
    missing_fields: string[];
    wire_key?: string;
  };
};

export class ContractValidationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ContractValidationError";
  }
}

/** Deserialize WASM/embedded transport bytes into envelope (no request normalization). */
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
