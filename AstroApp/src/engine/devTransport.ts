/**
 * Reference Python Transport Layer — dev-only HTTP to FastAPI.
 *
 * Used only when EXPO_PUBLIC_RUNTIME_MODE=dev.
 * NOT part of production/wasm/release runtime (Active Runtime Transport is WASM).
 */
import { isDevRuntime } from "@/config/runtimeMode";
import type {
  EngineFacade,
  EngineTransport,
  HealthResponse,
} from "@/engine/types";
import type { CalendarNowResponse } from "@/types/calendar";
import type { CosmologyLiveResponse } from "@/types/cosmologyLive";

const FETCH_TIMEOUT_MS = 12_000;

function devNetworkError(url: string, cause: unknown): string {
  const msg = cause instanceof Error ? cause.message : String(cause);
  if (cause instanceof Error && cause.name === "AbortError") {
    return `Timed out reaching ${url}. FastAPI dev server may be offline.`;
  }
  if (
    msg.includes("Network request failed") ||
    msg.includes("Failed to connect") ||
    msg.includes("fetch failed")
  ) {
    return (
      `Dev API not reachable at ${url}. ` +
      "Start FastAPI: poetry run python -m api.server"
    );
  }
  return msg;
}

/** DEV MODE ONLY — HTTP transport to FastAPI. Never loaded in release builds. */
export class DevHttpTransport implements EngineTransport {
  async query<T>(op: string, params: Record<string, unknown> = {}): Promise<T> {
    if (!isDevRuntime()) {
      throw new Error("HTTP engine transport is disabled in release mode");
    }
    const path = opToPath(op, params);
    const base = getDevApiBaseUrl();
    const url = `${base}${path}`;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
    try {
      const res = await fetch(url, {
        method: "GET",
        headers: { Accept: "application/json" },
        signal: controller.signal,
      });
      if (!res.ok) {
        throw new Error(`API ${res.status}: ${await res.text()}`);
      }
      return (await res.json()) as T;
    } catch (e) {
      throw new Error(devNetworkError(url, e));
    } finally {
      clearTimeout(timer);
    }
  }
}

function getDevApiBaseUrl(): string {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const { getApiBaseUrl } = require("@/config/endpoints") as typeof import("@/config/endpoints");
  return getApiBaseUrl();
}

function opToPath(op: string, params: Record<string, unknown>): string {
  const q = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) {
      q.set(key, String(value));
    }
  }
  const qs = q.size ? `?${q.toString()}` : "";

  switch (op) {
    case "health":
      return "/health";
    case "cosmology.live":
      return `/cosmology/live${qs}`;
    case "cosmology.state":
      return `/state${qs}`;
    case "cosmology.metadata.fields":
      return "/cosmology/metadata/fields";
    case "calendar.now":
      return "/calendar/now";
    case "calendar.ast":
      return `/calendar/ast${qs}`;
    case "calendar.month":
      return `/calendar/month${qs}`;
    case "calendar.registry":
      return "/calendar/registry";
    case "calendar.snapshot":
      return `/calendar/snapshot${qs}`;
    case "calendar.zodiac":
      return `/calendar/month${qs}`;
    case "calendar.navigate.month":
      return `/calendar/navigate/month${qs}`;
    case "calendar.navigate.year":
      return `/calendar/navigate/year${qs}`;
    case "validation.snapshot":
      return `/validation/snapshot/${encodeURIComponent(String(params.snapshot_id))}`;
    default:
      throw new Error(`Unknown dev HTTP op: ${op}`);
  }
}

function passParams(t?: number): Record<string, unknown> {
  return t !== undefined ? { t } : {};
}

export function createDevEngine(): EngineFacade {
  if (!isDevRuntime()) {
    throw new Error("createDevEngine() is dev-only");
  }
  const transport = new DevHttpTransport();

  return {
    getHealth: () => transport.query<HealthResponse>("health"),
    getCosmologyLive: (t?) =>
      transport.query<CosmologyLiveResponse>("cosmology.live", passParams(t)),
    getCalendar: () => transport.query<CalendarNowResponse>("calendar.now"),
    apiGet: (op, params) => transport.query(op, params ?? {}),
  };
}
