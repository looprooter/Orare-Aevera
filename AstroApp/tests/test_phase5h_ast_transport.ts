/**
 * Phase 5H — calendar.ast(t) deterministic at certified t after epoch sync.
 */
import {
  instantiateWithUtcClock,
  resolveOp,
} from "./temporal/temporalFirewallHelpers";

const CERTIFIED_T = 631_152_000.0;

async function main(): Promise<void> {
  const instance = await instantiateWithUtcClock(() => Date.now());
  const envelope = await resolveOp(instance, "calendar.ast", { t: CERTIFIED_T });
  if (envelope.status !== "ok") {
    throw new Error(`calendar.ast failed: ${JSON.stringify(envelope)}`);
  }
  const ast = envelope.result ?? {};
  console.log("calendar.ast at certified t", ast);
  if (ast.day !== 1 || ast.month !== 10 || ast.year !== 20) {
    throw new Error(`unexpected AST at t=${CERTIFIED_T}: ${JSON.stringify(ast)}`);
  }
  console.log("PHASE_5H_AST_PASS");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
