/**
 * Presentation Mayan epoch helper tests.
 * Run: npm run test:system-clock (from AstroApp/)
 */

import { MAYAN_EPOCH_MS, mayanAtomicSecondsToDate } from "../src/core/time/systemClock";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function testMayanEpochPresentationRoundTrip(): void {
  const t = 631_152_000;
  const date = mayanAtomicSecondsToDate(t);
  assert(date.getTime() === MAYAN_EPOCH_MS + t * 1000, "presentation round-trip");
}

async function main(): Promise<void> {
  console.log("Presentation time helper tests...\n");
  testMayanEpochPresentationRoundTrip();
  console.log("  ok Mayan epoch presentation round-trip");
  console.log("\nSYSTEM_CLOCK_OK");
}

main().catch((error) => {
  console.error("\nPresentation time helper FAILED:", error);
  process.exit(1);
});
