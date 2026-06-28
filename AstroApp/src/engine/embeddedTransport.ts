import { isOfflineRuntime, isReleaseRuntime } from "@/config/runtimeMode";
import { assertReleaseTransportAllowed } from "@/engine/releaseGuard";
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

/**
 * Phase 26B — mobile Python bridge removed. Tauri desktop IPC only (legacy).
 */
async function loadNativeBridge(): Promise<NativeEngineBridge | null> {
  throw new Error(
    "Mobile Python engine bridge removed (Phase 26B). Production uses bundled engine.wasm only.",
  );
}

/**
 * Tauri desktop IPC transport (legacy). Mobile and release builds use wasmMobileRuntime.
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

    await loadNativeBridge();
    throw new Error("Unreachable");
  }

  async query<T>(op: string, params: Record<string, unknown> = {}): Promise<T> {
    if (!isReleaseRuntime()) {
      throw new Error("EmbeddedEngineTransport is release-only");
    }
    const bridge = await this.resolveBridge();
    const raw = await bridge.query(JSON.stringify({ op, params }));
    return parseEngineResponse<T>(raw);
  }
}

export function createEmbeddedEngine(): EngineFacade {
  if (!isOfflineRuntime()) {
    throw new Error("createEmbeddedEngine() is offline-only — use dev or WASM runtime");
  }
  throw new Error(
    "Embedded engine transport disabled (Phase 26B). Use createWasmMobileEngine() for production.",
  );
}
