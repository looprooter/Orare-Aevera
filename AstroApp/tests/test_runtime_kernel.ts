/**
 * Runtime kernel lifecycle tests — Phase R-3E.
 * Run: npx tsx tests/test_runtime_kernel.ts (from AstroApp/)
 */

import { BackendRegistry } from "../src/engine/runtime/backendRegistryCore";
import type {
  BackendAdapter,
  BackendExecuteRequest,
  BackendHealth,
  BackendLocalState,
} from "../src/engine/runtime/backends/types";
import { RuntimeKernel } from "../src/engine/runtime/kernel/RuntimeKernelCore";
import { transportHealthEnvelope } from "../src/engine/runtime/syntheticHealth";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function createTrackingBackend(
  id: "calendar" | "cosmology",
  executeResult = JSON.stringify({ status: "ok", result: { id }, ok: true }),
): BackendAdapter & {
  initCount: number;
  execCount: number;
  shutdownCount: number;
  setForcedState(state: BackendLocalState): void;
  getForcedState(): BackendLocalState;
  resetCounts(): void;
} {
  const tracker = {
    initCount: 0,
    execCount: 0,
    shutdownCount: 0,
    forcedState: "uninitialized" as BackendLocalState,
  };

  return {
    id,
    get initCount() {
      return tracker.initCount;
    },
    get execCount() {
      return tracker.execCount;
    },
    get shutdownCount() {
      return tracker.shutdownCount;
    },
    setForcedState(state: BackendLocalState) {
      tracker.forcedState = state;
    },
    getForcedState() {
      return tracker.forcedState;
    },
    resetCounts() {
      tracker.initCount = 0;
      tracker.execCount = 0;
      tracker.shutdownCount = 0;
    },
    async initialize() {
      tracker.initCount += 1;
      tracker.forcedState = "ready";
    },
    async execute(request: BackendExecuteRequest) {
      tracker.execCount += 1;
      return executeResult.replace(`"id":"${id}"`, `"op":"${request.op}"`);
    },
    async health(): Promise<BackendHealth> {
      return tracker.forcedState === "ready"
        ? { status: "ok" }
        : { status: "degraded", detail: `${id} not ready` };
    },
    status() {
      return { id, state: tracker.forcedState };
    },
    async shutdown() {
      tracker.shutdownCount += 1;
      tracker.forcedState = "uninitialized";
    },
  };
}

async function main(): Promise<void> {
  console.log("Runtime kernel (R-3E)...\n");

  const registry = new BackendRegistry();
  const calendar = createTrackingBackend("calendar");
  const cosmology = createTrackingBackend("cosmology");
  registry.register(calendar);
  registry.register(cosmology);

  const kernel = new RuntimeKernel(registry);

  const initial = kernel.status();
  assert(initial.state === "uninitialized", "starts uninitialized");
  assert(initial.backends.calendar.state === "uninitialized", "calendar uninitialized");
  assert(initial.backends.cosmology.state === "uninitialized", "cosmology uninitialized");

  const healthEnvelope = await kernel.executeQuery("health");
  assert(healthEnvelope === transportHealthEnvelope(), "synthetic health unchanged");
  assert(calendar.initCount === 0, "health does not init calendar");
  assert(cosmology.initCount === 0, "health does not init cosmology");
  assert(kernel.status().state === "ready", "operational after health");

  const resetKernel = new RuntimeKernel(registry);
  await resetKernel.reset();
  const calendarRaw = await resetKernel.executeQuery("calendar.now");
  assert(calendar.initCount === 1, "lazy calendar init on first execute");
  assert(calendar.execCount === 1, "calendar execute once");
  assert(calendarRaw.includes('"op":"calendar.now"'), "calendar op forwarded");

  const cosmologyKernel = new RuntimeKernel(registry);
  await cosmologyKernel.reset();
  cosmology.setForcedState("uninitialized");
  calendar.setForcedState("uninitialized");
  await cosmologyKernel.executeQuery("cosmology.live", { t: 1 });
  assert(cosmology.initCount >= 1, "lazy cosmology init on first execute");
  assert(cosmology.execCount >= 1, "cosmology execute");

  const eagerKernel = new RuntimeKernel(registry);
  await eagerKernel.reset();
  calendar.setForcedState("uninitialized");
  cosmology.setForcedState("uninitialized");
  calendar.resetCounts();
  cosmology.resetCounts();
  await eagerKernel.initialize();
  assert(eagerKernel.status().state === "ready", "explicit initialize -> ready");
  assert(eagerKernel.status().initializedAt !== undefined, "initializedAt set");
  assert(calendar.initCount === 1, "initialize calls calendar");
  assert(cosmology.initCount === 1, "initialize calls cosmology");

  const failCalendar = createTrackingBackend("calendar");
  const failRegistry = new BackendRegistry();
  failRegistry.register({
    ...failCalendar,
    async initialize() {
      throw new Error("calendar init failed");
    },
  });
  failRegistry.register(createTrackingBackend("cosmology"));
  const failedKernel = new RuntimeKernel(failRegistry);
  try {
    await failedKernel.initialize();
    throw new Error("expected initialize failure");
  } catch (error) {
    assert(error instanceof Error && error.message.includes("calendar init failed"), "init error");
  }
  assert(failedKernel.status().state === "failed", "failed state on init error");
  assert(failedKernel.status().lastError?.includes("calendar init failed"), "lastError captured");

  const shutdownKernel = new RuntimeKernel(registry);
  await shutdownKernel.initialize();
  await shutdownKernel.shutdown();
  assert(shutdownKernel.status().state === "shutdown", "shutdown state");
  assert(cosmology.shutdownCount >= 1, "cosmology shutdown");
  assert(calendar.shutdownCount >= 1, "calendar shutdown");

  try {
    await shutdownKernel.executeQuery("calendar.now");
    throw new Error("expected execute after shutdown to fail");
  } catch (error) {
    assert(error instanceof Error && error.message.includes("shutdown"), "execute blocked");
  }

  await shutdownKernel.reset();
  assert(shutdownKernel.status().state === "uninitialized", "reset -> uninitialized");

  const health = await shutdownKernel.health();
  assert(health.state === "uninitialized", "health reports kernel state");
  assert(health.backends.calendar.status === "degraded", "degraded calendar before init");
  assert(health.status === "degraded", "aggregate degraded when uninitialized");

  console.log("  ok lifecycle state machine");
  console.log("  ok lazy backend loading");
  console.log("  ok initialize / shutdown / reset coordination");
  console.log("\nRUNTIME_KERNEL_OK");
}

main().catch((error) => {
  console.error("\nRUNTIME_KERNEL_FAILED:", error);
  process.exit(1);
});
