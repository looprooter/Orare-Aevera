/**
 * Backend registry tests — Phase R-3C.
 * Run: npx tsx tests/test_backend_registry.ts (from AstroApp/)
 */

import {
  BackendRegistry,
  setDefaultBackendRegistryRef,
} from "../src/engine/runtime/backendRegistryCore";
import type { BackendAdapter } from "../src/engine/runtime/backends/types";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function mockBackend(id: "calendar" | "cosmology"): BackendAdapter {
  return {
    id,
    async initialize() {},
    async execute() {
      return JSON.stringify({ status: "ok", result: {}, ok: true });
    },
    async health() {
      return { status: "ok" as const };
    },
    status() {
      return { id, state: "uninitialized" as const };
    },
    async shutdown() {},
  };
}

async function main(): Promise<void> {
  console.log("Backend registry (R-3C)...\n");

  const registry = new BackendRegistry();
  registry.register(mockBackend("calendar"));
  registry.register(mockBackend("cosmology"));

  assert(registry.has("calendar"), "calendar registered");
  assert(registry.has("cosmology"), "cosmology registered");
  assert(registry.list().length === 2, "exactly two backends");
  assert(registry.get("calendar").id === "calendar", "calendar id");
  assert(registry.get("cosmology").id === "cosmology", "cosmology id");

  const statuses = registry.status();
  assert(statuses.length === 2, "status snapshots");

  try {
    registry.register(mockBackend("calendar"));
    throw new Error("expected duplicate register to fail");
  } catch (error) {
    assert(
      error instanceof Error && error.message.includes("already registered"),
      "duplicate registration rejected",
    );
  }

  setDefaultBackendRegistryRef(null);

  console.log("  ok registry identity and lookup");
  console.log("\nBACKEND_REGISTRY_OK");
}

main().catch((error) => {
  console.error("\nBACKEND_REGISTRY_FAILED:", error);
  process.exit(1);
});
