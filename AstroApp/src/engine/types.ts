import type { CalendarNowResponse } from "@/types/calendar";
import type { CosmologyLiveResponse } from "@/types/cosmologyLive";

export type UaecHealthDiagnostics = {
  wasm: string;
  artifact_policy: string;
  engine_bridge: string;
};

export type HealthResponse = {
  status: string;
  version?: string;
  runtime?: string;
  mode?: string;
  engine?: string;
  host_dependency?: string;
  diagnostics?: UaecHealthDiagnostics;
};

export type EngineQueryRequest = {
  op: string;
  params?: Record<string, unknown>;
};

export type EngineQueryResponse<T = unknown> =
  | { ok: true; result: T }
  | { ok: false; error: string };

export interface EngineTransport {
  query<T>(op: string, params?: Record<string, unknown>): Promise<T>;
}

export type EngineFacade = {
  getHealth(): Promise<HealthResponse>;
  getCalendar(): Promise<CalendarNowResponse>;
  getCosmologyLive(t?: number): Promise<CosmologyLiveResponse>;
  apiGet<T>(op: string, params?: Record<string, unknown>): Promise<T>;
};
