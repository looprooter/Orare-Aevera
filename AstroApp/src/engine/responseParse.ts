import { parseContractEnvelope } from "@/shared/contractValidator";
import type { EngineQueryResponse } from "@/engine/types";

/** Parse JSON from engine.query (dev, embedded, and WASM transports). */
export function parseEngineResponse<T>(raw: string): T {
  try {
    const envelope = parseContractEnvelope<T>(raw);
    if (envelope.status !== "ok") {
      throw new Error(envelope.error || "Engine query failed");
    }
    return envelope.result;
  } catch {
    const legacy = JSON.parse(raw) as EngineQueryResponse<T>;
    if (legacy.ok === false) {
      throw new Error(legacy.error || "Engine query failed");
    }
    if (legacy.ok === true) {
      return legacy.result;
    }
    throw new Error("Unrecognized engine response envelope");
  }
}
