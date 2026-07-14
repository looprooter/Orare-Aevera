/**
 * R-2 — HostBridge: React Native ↔ embedded Pyodide WebView transport.
 *
 * Singleton. UI and substrates never touch Pyodide; they request through this bridge.
 */

import {
  HOST_PROTOCOL_VERSION,
  isHostEvent,
  isHostResponse,
  parseHostInbound,
  type CosmologyExecutePayload,
  type HostCommand,
  type HostEvent,
  type HostInitPayload,
  type HostLifecycleState,
  type HostRequest,
  type HostResponse,
} from "./HostProtocol";
import { STAGE, stageFail, stagePass } from "./stageLog";

export type HostTransport = {
  /** Post a JSON string into the WebView. */
  postMessage: (json: string) => void;
  /** Request WebView remount / crash recovery. */
  recover: () => void;
};

type Pending = {
  resolve: (value: HostResponse) => void;
  reject: (error: Error) => void;
  timer: ReturnType<typeof setTimeout>;
};

const DEFAULT_TIMEOUT_MS = 120_000;

class HostBridgeImpl {
  private transport: HostTransport | null = null;
  private nextId = 1;
  private pending = new Map<number, Pending>();
  private lifecycle: HostLifecycleState = "unattached";
  private generation = 0;
  private attachWaiters: Array<() => void> = [];
  private bridgeReadyWaiters: Array<() => void> = [];
  private bridgeDomReady = false;
  private lastError: string | null = null;
  private listeners = new Set<(event: HostEvent) => void>();

  getLifecycle(): HostLifecycleState {
    return this.lifecycle;
  }

  getLastError(): string | null {
    return this.lastError;
  }

  getGeneration(): number {
    return this.generation;
  }

  onEvent(listener: (event: HostEvent) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  /** Called by PyodideHost when the WebView transport is live. */
  attach(transport: HostTransport): void {
    this.transport = transport;
    this.lifecycle = "initializing";
    this.bridgeDomReady = false;
    stagePass(STAGE.HOSTBRIDGE_MOUNTED, `generation=${this.generation}`);
    for (const wake of this.attachWaiters.splice(0)) {
      wake();
    }
  }

  detach(): void {
    this.transport = null;
    this.bridgeDomReady = false;
    if (this.lifecycle !== "shutdown") {
      this.lifecycle = "unattached";
    }
    this.rejectAllPending("Pyodide host detached");
  }

  /** Inbound JSON from WebView `onMessage`. */
  handleMessage(raw: string): void {
    const message = parseHostInbound(raw);
    if (!message) {
      console.warn("[Orae HostBridge] ignored inbound:", raw.slice(0, 200));
      return;
    }

    if (isHostEvent(message)) {
      this.dispatchEvent(message);
      return;
    }

    if (isHostResponse(message)) {
      const pending = this.pending.get(message.id);
      if (!pending) {
        return;
      }
      clearTimeout(pending.timer);
      this.pending.delete(message.id);
      if (this.lifecycle === "busy") {
        this.lifecycle = "idle";
      }
      pending.resolve(message);
    }
  }

  private dispatchEvent(event: HostEvent): void {
    if (event.type === "lifecycle" && event.state) {
      this.lifecycle = event.state;
      if (event.state === "ready" || event.state === "idle") {
        this.bridgeDomReady = true;
        for (const wake of this.bridgeReadyWaiters.splice(0)) {
          wake();
        }
      }
      if (event.state === "failed" && event.detail) {
        this.lastError = event.detail;
      }
      if (event.state === "ready") {
        this.lastError = null;
      }
    }
    if (event.type === "log" && event.message) {
      const line = `[Orae Host] ${event.message}`;
      if (event.level === "error") {
        console.error(line);
      } else if (event.level === "warn") {
        console.warn(line);
      } else {
        console.log(line);
      }
    }
    for (const listener of this.listeners) {
      try {
        listener(event);
      } catch (error) {
        console.error("[Orae HostBridge] listener error", error);
      }
    }
  }

  async waitForAttach(timeoutMs = 30_000): Promise<void> {
    if (this.transport) {
      return;
    }
    await new Promise<void>((resolve, reject) => {
      const timer = setTimeout(
        () => reject(new Error("Pyodide Host WebView did not attach in time")),
        timeoutMs,
      );
      this.attachWaiters.push(() => {
        clearTimeout(timer);
        resolve();
      });
    });
  }

  async waitForBridgeDom(timeoutMs = 60_000): Promise<void> {
    await this.waitForAttach(timeoutMs);
    if (this.bridgeDomReady) {
      return;
    }
    await new Promise<void>((resolve, reject) => {
      const timer = setTimeout(
        () => reject(new Error("Pyodide host.html did not signal bridge ready")),
        timeoutMs,
      );
      this.bridgeReadyWaiters.push(() => {
        clearTimeout(timer);
        resolve();
      });
    });
  }

  async request(
    command: HostCommand,
    payload?: HostRequest["payload"],
    timeoutMs = DEFAULT_TIMEOUT_MS,
  ): Promise<HostResponse> {
    await this.waitForAttach();
    if (!this.transport) {
      throw new Error("Pyodide host transport unavailable");
    }

    const id = this.nextId++;
    const message: HostRequest = {
      protocol: HOST_PROTOCOL_VERSION,
      id,
      command,
      payload: payload as Record<string, unknown> | undefined,
    };

    this.lifecycle = "busy";

    return new Promise<HostResponse>((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        this.lifecycle = "failed";
        this.lastError = `Host command timed out: ${command}`;
        reject(new Error(this.lastError));
      }, timeoutMs);

      this.pending.set(id, { resolve, reject, timer });
      try {
        this.transport!.postMessage(JSON.stringify(message));
      } catch (error) {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(error instanceof Error ? error : new Error(String(error)));
      }
    });
  }

  async init(payload: HostInitPayload, timeoutMs = DEFAULT_TIMEOUT_MS): Promise<void> {
    await this.waitForBridgeDom();
    const response = await this.request("host.init", payload, timeoutMs);
    if (!response.success) {
      this.lifecycle = "failed";
      this.lastError = response.error ?? "host.init failed";
      stageFail(STAGE.HOST_INIT, this.lastError);
      throw new Error(this.lastError);
    }
    this.lifecycle = "ready";
    this.lastError = null;
    stagePass(STAGE.HOST_INIT, "Pyodide+COSMOLOGY initialized in WebView");
  }

  async executeCosmology(payload: CosmologyExecutePayload): Promise<unknown> {
    const response = await this.request("cosmology.execute", payload);
    if (!response.success) {
      stageFail(STAGE.COSMOLOGY_STATE, response.error ?? "cosmology.execute failed");
      throw new Error(response.error ?? "cosmology.execute failed");
    }
    stagePass(STAGE.COSMOLOGY_STATE, String(payload.op ?? "cosmology.execute"));
    stagePass(STAGE.RESULT_RETURNED);
    return response.result;
  }

  async ping(): Promise<boolean> {
    try {
      const response = await this.request("host.ping", {}, 10_000);
      if (response.success) {
        stagePass(STAGE.HEARTBEAT, "host.ping");
      } else {
        stageFail(STAGE.HEARTBEAT, response.error ?? "ping failed");
      }
      return response.success;
    } catch (error) {
      stageFail(
        STAGE.HEARTBEAT,
        error instanceof Error ? error.message : String(error),
      );
      return false;
    }
  }

  /**
   * Crash recovery: reject pending work, bump generation, ask PyodideHost to remount.
   */
  recover(reason = "host recovery requested"): void {
    this.generation += 1;
    this.lastError = reason;
    this.rejectAllPending(reason);
    this.bridgeDomReady = false;
    this.lifecycle = "initializing";
    this.transport?.recover();
  }

  async shutdown(): Promise<void> {
    try {
      if (this.transport) {
        await this.request("host.shutdown", {}, 10_000);
      }
    } catch {
      // ignore
    }
    this.lifecycle = "shutdown";
    this.detach();
  }

  private rejectAllPending(reason: string): void {
    for (const [id, pending] of this.pending) {
      clearTimeout(pending.timer);
      pending.reject(new Error(reason));
      this.pending.delete(id);
    }
  }
}

/** Process-wide host bridge. */
export const HostBridge = new HostBridgeImpl();
