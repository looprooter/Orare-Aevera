/**
 * OBS-3G2 Phase 4 — Runtime Invariants harness.
 * Architectural certification helpers only — no production behavior.
 */

export type InvariantStatus = "PASS" | "FAIL" | "SKIP";

export type InvariantResult = {
  category: string;
  name: string;
  status: InvariantStatus;
  detail?: string;
};

export class InvariantFailure extends Error {
  constructor(message: string) {
    super(message);
    this.name = "InvariantFailure";
  }
}

export function assertInvariant(condition: boolean, message: string): void {
  if (!condition) {
    throw new InvariantFailure(message);
  }
}

export async function runInvariant(
  category: string,
  name: string,
  fn: () => void | Promise<void>,
): Promise<InvariantResult> {
  try {
    await fn();
    return { category, name, status: "PASS" };
  } catch (error) {
    const detail = error instanceof Error ? error.message : String(error);
    if (detail.startsWith("SKIP:")) {
      return { category, name, status: "SKIP", detail: detail.slice(5).trim() };
    }
    return { category, name, status: "FAIL", detail };
  }
}

export function printInvariantReport(results: InvariantResult[]): number {
  const categories = [...new Set(results.map((r) => r.category))];
  console.log("");
  console.log("==============================");
  console.log("Orae Runtime Invariants");
  console.log("==============================");
  console.log("");

  for (const category of categories) {
    const rows = results.filter((r) => r.category === category);
    const failed = rows.filter((r) => r.status === "FAIL");
    const skipped = rows.filter((r) => r.status === "SKIP");
    const passed = rows.filter((r) => r.status === "PASS");
    let line = `${category.padEnd(24, ".")} `;
    if (failed.length > 0) {
      line += "FAIL";
    } else if (passed.length === 0 && skipped.length > 0) {
      line += "SKIP";
    } else {
      line += "PASS";
    }
    console.log(line);
    for (const row of failed) {
      console.log(`  × ${row.name}: ${row.detail ?? "failed"}`);
    }
    for (const row of skipped) {
      console.log(`  · ${row.name}: skipped${row.detail ? ` (${row.detail})` : ""}`);
    }
  }

  const pass = results.filter((r) => r.status === "PASS").length;
  const fail = results.filter((r) => r.status === "FAIL").length;
  const skip = results.filter((r) => r.status === "SKIP").length;
  const total = results.length;

  console.log("");
  console.log("Runtime Invariants");
  console.log("");
  if (fail === 0) {
    console.log(`PASS ${pass} / ${total}${skip ? ` (${skip} skipped)` : ""}`);
  } else {
    console.log(`FAIL ${fail} failed, ${pass} passed, ${skip} skipped (of ${total})`);
  }
  console.log("");
  return fail === 0 ? 0 : 1;
}
