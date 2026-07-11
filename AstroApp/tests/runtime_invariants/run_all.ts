/**
 * OBS-3G2 Phase 4 — Runtime Invariants Suite entrypoint.
 *
 * Architectural certification tests only. Does not modify Runtime 1.0.
 *
 * Run from AstroApp/:
 *   npx tsx tests/runtime_invariants/run_all.ts
 *   npm run runtime-invariants
 */

import { runBootstrapInvariants } from "./bootstrap";
import { runBrowserBootInvariants } from "./browser_boot";
import { runContractInvariants } from "./contract";
import { printInvariantReport, type InvariantResult } from "./harness";
import { runIdentityInvariants } from "./identity";
import { runLauncherInvariants } from "./launcher";
import { runPipelineInvariants } from "./pipeline";
import { runTransportInvariants } from "./transport";
import { runWitnessInvariants } from "./witness";

async function main(): Promise<void> {
  const results: InvariantResult[] = [];
  results.push(...(await runIdentityInvariants()));
  results.push(...(await runWitnessInvariants()));
  results.push(...(await runTransportInvariants()));
  results.push(...(await runBootstrapInvariants()));
  results.push(...(await runLauncherInvariants()));
  results.push(...(await runBrowserBootInvariants()));
  results.push(...(await runContractInvariants()));
  results.push(...(await runPipelineInvariants()));

  const code = printInvariantReport(results);
  process.exit(code);
}

main().catch((error) => {
  console.error(error instanceof Error ? error.stack || error.message : error);
  process.exit(1);
});
