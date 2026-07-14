/**
 * RuntimeKernel core — no production singleton imports (Phase R-3E).
 *
 * Test and tooling entry: inject BackendRegistry via constructor.
 */

import type { BackendId } from "@/engine/runtime/backends/types";
import type { BackendRegistry } from "@/engine/runtime/backendRegistryCore";
import {
  isBackendRoute,
  resolveBackendForOperation,
} from "@/engine/runtime/dispatcher";
import { transportHealthEnvelope } from "@/engine/runtime/syntheticHealth";

import type { ResolvedRuntimeBundle } from "@/runtime/bootstrap";

import type { RuntimeHealth, RuntimeHealthStatus, RuntimeStatus } from "./RuntimeStatus";
import type { RuntimeState } from "./RuntimeState";

export type RuntimeInitializeOptions = {
  wasmPath?: string;
  runtimeBundle?: ResolvedRuntimeBundle;
};

export class RuntimeKernel {
  private readonly registry: BackendRegistry;
  private state: RuntimeState = "uninitialized";
  private initializedAt?: number;
  private lastError?: string;
  private initPromise: Promise<void> | null = null;
  private bootstrapBundle: ResolvedRuntimeBundle | null = null;

  constructor(registry: BackendRegistry) {
    this.registry = registry;
  }

  /** Authoritative runtime readiness snapshot. */
  status(): RuntimeStatus {
    return {
      state: this.state,
      initializedAt: this.initializedAt,
      lastError: this.lastError,
      backends: {
        calendar: this.registry.get("calendar").status(),
        cosmology: this.registry.get("cosmology").status(),
      },
    };
  }

  /** Eagerly initialize all backends (explicit lifecycle entry). */
  async initialize(options?: RuntimeInitializeOptions): Promise<void> {
    if (options?.runtimeBundle) {
      this.bootstrapBundle = options.runtimeBundle;
    }
    if (this.state === "shutdown") {
      throw new Error("Runtime kernel is shutdown");
    }
    if (this.state === "ready" && this.initializedAt !== undefined) {
      return;
    }
    if (this.initPromise) {
      return this.initPromise;
    }

    this.state = "initializing";
    this.lastError = undefined;

    this.initPromise = this.runInitialize(options).finally(() => {
      this.initPromise = null;
    });
    return this.initPromise;
  }

  /**
   * Execute a contract operation — returns raw envelope JSON.
   * Lazy backend loading preserved: backends initialize on first routed execute.
   */
  async executeQuery(
    op: string,
    params: Record<string, unknown> = {},
  ): Promise<string> {
    if (this.state === "shutdown") {
      throw new Error("Runtime kernel is shutdown");
    }

    const route = resolveBackendForOperation(op);
    if (!isBackendRoute(route)) {
      this.markOperational();
      return transportHealthEnvelope();
    }

    await this.ensureBackendReady(route, params);

    const result = await this.registry.get(route).execute({ op, params });
    this.markOperational();
    return result;
  }

  /** Aggregated runtime health — kernel state plus per-backend health. */
  async health(): Promise<RuntimeHealth> {
    const calendar = await this.registry.get("calendar").health();
    const cosmology = await this.registry.get("cosmology").health();

    const status = this.aggregateHealthStatus(calendar.status, cosmology.status);
    const detail =
      this.state === "failed"
        ? this.lastError
        : status !== "ok"
          ? this.healthDetail(calendar.status, cosmology.status)
          : undefined;

    return {
      status,
      state: this.state,
      detail,
      backends: { calendar, cosmology },
    };
  }

  /** Release backend resources and enter SHUTDOWN. */
  async shutdown(): Promise<void> {
    if (this.state === "shutdown") {
      return;
    }
    await this.shutdownBackends();
    this.state = "shutdown";
  }

  /** Coordinated reset — shutdown backends, clear kernel lifecycle state. */
  async reset(): Promise<void> {
    if (this.state !== "shutdown") {
      await this.shutdownBackends();
    }
    this.state = "uninitialized";
    this.initializedAt = undefined;
    this.lastError = undefined;
    this.initPromise = null;
    this.bootstrapBundle = null;
  }

  private backendInitializeOptions(wasmPath?: string) {
    return {
      wasmPath,
      runtimeBundle: this.bootstrapBundle ?? undefined,
    };
  }

  private async runInitialize(options?: RuntimeInitializeOptions): Promise<void> {
    try {
      const initOpts = this.backendInitializeOptions(options?.wasmPath);
      await this.registry.get("calendar").initialize(initOpts);
      try {
        await this.registry.get("cosmology").initialize(initOpts);
      } catch (cosmoError) {
        const message =
          cosmoError instanceof Error ? cosmoError.message : String(cosmoError);
        // R-1: Expo/Hermes cannot run the browser Pyodide loader. Calendar + UI
        // must still boot; cosmology waits for native WebView host.
        if (message.includes("Pyodide native host required")) {
          console.error(`[Orae] Cosmology deferred on native shell: ${message}`);
          this.lastError = message;
        } else {
          throw cosmoError;
        }
      }
      this.state = "ready";
      this.initializedAt = Date.now();
    } catch (error) {
      this.state = "failed";
      this.lastError = error instanceof Error ? error.message : String(error);
      throw error;
    }
  }

  private async ensureBackendReady(
    route: BackendId,
    params: Record<string, unknown>,
  ): Promise<void> {
    const backend = this.registry.get(route);
    const snap = backend.status();
    if (snap.state === "ready") {
      return;
    }

    const wasmPath =
      route === "calendar" && typeof params.wasmPath === "string"
        ? params.wasmPath
        : undefined;

    await backend.initialize(this.backendInitializeOptions(wasmPath));
  }

  private async shutdownBackends(): Promise<void> {
    await this.registry.get("cosmology").shutdown();
    await this.registry.get("calendar").shutdown();
  }

  private markOperational(): void {
    if (this.state === "uninitialized" || this.state === "failed") {
      this.state = "ready";
    }
  }

  private aggregateHealthStatus(
    calendarStatus: RuntimeHealth["backends"]["calendar"]["status"],
    cosmologyStatus: RuntimeHealth["backends"]["cosmology"]["status"],
  ): RuntimeHealthStatus {
    if (
      this.state === "failed" ||
      this.state === "shutdown" ||
      calendarStatus === "failed" ||
      cosmologyStatus === "failed"
    ) {
      return "failed";
    }
    if (
      this.state === "uninitialized" ||
      this.state === "initializing" ||
      calendarStatus === "degraded" ||
      cosmologyStatus === "degraded"
    ) {
      return "degraded";
    }
    return "ok";
  }

  private healthDetail(
    calendarStatus: RuntimeHealth["backends"]["calendar"]["status"],
    cosmologyStatus: RuntimeHealth["backends"]["cosmology"]["status"],
  ): string | undefined {
    if (calendarStatus === "degraded") {
      return "calendar backend degraded";
    }
    if (cosmologyStatus === "degraded") {
      return "cosmology backend degraded";
    }
    if (this.state === "uninitialized") {
      return "runtime not initialized";
    }
    if (this.state === "initializing") {
      return "runtime initializing";
    }
    return undefined;
  }
}
