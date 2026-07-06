/**
 * Phase 5I — WASM calendar.now() must derive t from COSMOLOGY-synchronized epoch.
 */
import {
  instantiateWithUtcClock,
  mayanAtomicSFromUtcMs,
  resolveOp,
  WASM_MAYAN_EPOCH_UNIX_MS,
} from "./temporal/temporalFirewallHelpers";

const FIXED_UTC_MS = Date.UTC(2026, 5, 26, 16, 55, 0, 0);

async function main(): Promise<void> {
  const expectedT = mayanAtomicSFromUtcMs(FIXED_UTC_MS);
  const instance = await instantiateWithUtcClock(() => FIXED_UTC_MS);
  const envelope = await resolveOp(instance, "calendar.now");
  if (envelope.status !== "ok") {
    throw new Error(`calendar.now failed: ${JSON.stringify(envelope)}`);
  }
  const wasmT = envelope.result?.mayan_atomic_s;
  if (typeof wasmT !== "number") {
    throw new Error("calendar.now missing mayan_atomic_s");
  }
  const delta = wasmT - expectedT;
  console.log("WASM_MAYAN_EPOCH_UNIX_MS", WASM_MAYAN_EPOCH_UNIX_MS);
  console.log("expected t", expectedT);
  console.log("wasm t", wasmT);
  console.log("delta", delta);
  if (Math.abs(delta) > 0.001) {
    throw new Error(`epoch drift: delta=${delta}s`);
  }
  console.log("PHASE_5I_WASM_PASS");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
