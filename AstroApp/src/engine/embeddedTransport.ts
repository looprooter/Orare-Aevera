import { isReleaseRuntime, isWasmRuntime } from "@/config/runtimeMode";
import {
  assertNativeBridgeOnly,
  assertReleaseTransportAllowed,
} from "@/engine/releaseGuard";
import { parseEngineResponse } from "@/engine/responseParse";
import type { EngineFacade, EngineTransport } from "@/engine/types";
import type { CalendarNowResponse } from "@/types/calendar";
import type { CosmologyLiveResponse, ObservatoryPlatforms } from "@/types/cosmologyLive";

type NativeEngineBridge = {
  query(request: string): Promise<string>;
};

declare global {
  interface Window {
    __TAURI_INTERNALS__?: unknown;
  }
}

async function loadTauriInvoke(): Promise<
  (cmd: string, args: Record<string, unknown>) => Promise<unknown>
> {
  const mod = await import("@tauri-apps/api/core");
  return mod.invoke;
}

async function loadNativeBridge(): Promise<NativeEngineBridge | null> {
  try {
    const mod = await import("orae-engine");
    if (mod?.OraeEngine?.query) {
      return mod.OraeEngine as NativeEngineBridge;
    }
  } catch {
    // Expected when native module is not linked (web dev preview only).
  }
  return null;
}

/**
 * RELEASE MODE ONLY — native bridge → engine.query (stdin/stdout JSON).
 * No HTTP. No fetch. No cache fallback on failure.
 */
export class EmbeddedEngineTransport implements EngineTransport {
  private bridgePromise: Promise<NativeEngineBridge> | null = null;

  private async resolveBridge(): Promise<NativeEngineBridge> {
    assertReleaseTransportAllowed("embedded");

    if (typeof window !== "undefined" && window.__TAURI_INTERNALS__) {
      const invoke = await loadTauriInvoke();
      return {
        query: async (request: string) => {
          const result = await invoke("engine_query", { request });
          return typeof result === "string" ? result : JSON.stringify(result);
        },
      };
    }

    if (!this.bridgePromise) {
      this.bridgePromise = (async () => {
        const native = await loadNativeBridge();
        assertNativeBridgeOnly(native != null, "mobile");
        return native as NativeEngineBridge;
      })();
    }
    return this.bridgePromise;
  }

  async query<T>(op: string, params: Record<string, unknown> = {}): Promise<T> {
    if (isWasmRuntime()) {
      throw new Error(
        "EmbeddedEngineTransport is disabled in wasm mode — use wasmMobileRuntime",
      );
    }
    if (!isReleaseRuntime()) {
      throw new Error("EmbeddedEngineTransport is release-only");
    }
    const bridge = await this.resolveBridge();
    const raw = await bridge.query(JSON.stringify({ op, params }));
    return parseEngineResponse<T>(raw);
  }
}

export function createEmbeddedEngine(): EngineFacade {
  if (!isReleaseRuntime()) {
    throw new Error("createEmbeddedEngine() is release-only");
  }
  const transport = new EmbeddedEngineTransport();

  return {
    getHealth: () => transport.query("health"),
    getCosmologyLive: (t?) =>
      transport.query("cosmology.live", t !== undefined ? { t } : {}),
    getObservatory: async (t?) => {
      const live = await transport.query<CosmologyLiveResponse>(
        "cosmology.live",
        t !== undefined ? { t } : {},
      );
      return live.view_model.observatory as ObservatoryPlatforms;
    },
    getCalendar: () => transport.query<CalendarNowResponse>("calendar.now"),
    apiGet: (op, params) => transport.query(op, params),
  };
}
