import type { EngineQueryResponse } from "@/engine/types";

/** Parse JSON from engine.query (shared by dev + embedded transports). */
export function parseEngineResponse<T>(raw: string): T {
  const parsed = JSON.parse(raw) as EngineQueryResponse<T>;
  if (!parsed.ok) {
    throw new Error(parsed.error || "Embedded engine query failed");
  }
  return parsed.result;
}
