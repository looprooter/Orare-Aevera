import { isDevRuntime } from "@/config/runtimeMode";
import type {
  EngineFacade,
  EngineTransport,
  HealthResponse,
} from "@/engine/types";
import type { CalendarNowResponse } from "@/types/calendar";
import type { CosmologyLiveResponse, ObservatoryPlatforms } from "@/types/cosmologyLive";

const FETCH_TIMEOUT_MS = 12_000;

type CacheKey = "health" | "observatory" | "calendar" | "cosmologyLive";
const memoryCache: Partial<Record<CacheKey, unknown>> = {};

function cacheSet<T>(key: CacheKey, value: T): void {
  memoryCache[key] = value;
}

export function getCachedResponse<T>(key: CacheKey): T | undefined {
  return memoryCache[key] as T | undefined;
}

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
  // Local import — endpoints.ts throws in release mode by design.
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
    case "cosmology.metadata.fields":
      return "/cosmology/metadata/fields";
    case "calendar.now":
      return "/calendar/now";
    case "calendar.month":
      return `/calendar/month${qs}`;
    case "calendar.registry":
      return "/calendar/registry";
    case "calendar.snapshot":
      return `/calendar/snapshot${qs}`;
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

export function createDevEngine(): EngineFacade {
  if (!isDevRuntime()) {
    throw new Error("createDevEngine() is dev-only");
  }
  const transport = new DevHttpTransport();

  async function queryWithCache<T>(
    cacheKey: CacheKey | null,
    op: string,
    params?: Record<string, unknown>,
  ): Promise<T> {
    try {
      const result = await transport.query<T>(op, params);
      if (cacheKey) cacheSet(cacheKey, result);
      return result;
    } catch (e) {
      if (cacheKey) {
        const cached = getCachedResponse<T>(cacheKey);
        if (cached) return cached;
      }
      throw e;
    }
  }

  return {
    getHealth: () => queryWithCache<HealthResponse>("health", "health"),
    getCosmologyLive: (t?) =>
      queryWithCache<CosmologyLiveResponse>("cosmologyLive", "cosmology.live", {
        ...(t !== undefined ? { t } : {}),
      }),
    getObservatory: async (t?) => {
      const live = await queryWithCache<CosmologyLiveResponse>(
        "cosmologyLive",
        "cosmology.live",
        t !== undefined ? { t } : {},
      );
      cacheSet("observatory", live.view_model.observatory);
      return live.view_model.observatory;
    },
    getCalendar: () =>
      queryWithCache<CalendarNowResponse>("calendar", "calendar.now"),
    apiGet: (op, params) => transport.query(op, params),
  };
}

export { parseEngineResponse };
