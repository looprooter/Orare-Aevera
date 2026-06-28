import type { CalendarNowResponse } from "@/types/calendar";
import type { CosmologyLiveResponse, ObservatoryPlatforms } from "@/types/cosmologyLive";

export type HealthResponse = {
  status: string;
  version?: string;
  runtime?: string;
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
  getObservatory(t?: number): Promise<ObservatoryPlatforms>;
  getCalendar(): Promise<CalendarNowResponse>;
  getCosmologyLive(t?: number): Promise<CosmologyLiveResponse>;
  apiGet<T>(op: string, params?: Record<string, unknown>): Promise<T>;
};
