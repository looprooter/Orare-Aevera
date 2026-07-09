/**
 * Operation dispatcher routing tests — Phase R-3D.
 * Run: npx tsx tests/test_operation_dispatcher.ts (from AstroApp/)
 */

import {
  isBackendRoute,
  isCalendarOperation,
  isCosmologyOperation,
  resolveBackendForOperation,
} from "../src/engine/runtime/dispatcher";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function main(): void {
  console.log("Operation dispatcher (R-3D)...\n");

  assert(resolveBackendForOperation("health") === "health", "health route");
  assert(!isBackendRoute("health"), "health is synthetic");

  assert(resolveBackendForOperation("calendar.now") === "calendar", "calendar.now");
  assert(resolveBackendForOperation("validation.snapshot") === "calendar", "validation.snapshot");
  assert(isCalendarOperation("calendar.ast"), "calendar prefix");
  assert(!isCalendarOperation("cosmology.live"), "not calendar");

  assert(resolveBackendForOperation("cosmology.live") === "cosmology", "cosmology.live");
  assert(resolveBackendForOperation("cosmology.state") === "cosmology", "cosmology.state");
  assert(resolveBackendForOperation("state.query") === "cosmology", "state.query");
  assert(isCosmologyOperation("cosmology.metadata.fields"), "cosmology prefix");

  assert(resolveBackendForOperation("unknown.op") === "calendar", "default calendar route");
  assert(isBackendRoute("calendar"), "calendar is backend route");
  assert(isBackendRoute("cosmology"), "cosmology is backend route");

  assert(
    resolveBackendForOperation("calendar.now") === resolveBackendForOperation("calendar.now"),
    "deterministic",
  );

  console.log("  ok frozen routing table");
  console.log("\nOPERATION_DISPATCHER_OK");
}

main();
