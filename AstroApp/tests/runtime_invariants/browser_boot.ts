/** Browser cold-boot invariants. */

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import { REPO_ROOT, resolveInvariantBundleRoot } from "./paths";

function browserBootSkipped(): string | null {
  const flag = (process.env.ORAE_SKIP_BROWSER_BOOT || "").trim().toLowerCase();
  if (flag === "1" || flag === "true" || flag === "yes") {
    return "ORAE_SKIP_BROWSER_BOOT=1";
  }
  return null;
}

export async function runBrowserBootInvariants(): Promise<InvariantResult[]> {
  const category = "Browser Boot";
  return [
    await runInvariant(category, "loadPyodide indexURL cold-boot PASS", () => {
      const skip = browserBootSkipped();
      if (skip) {
        throw new Error(`SKIP: ${skip}`);
      }
      const root = resolveInvariantBundleRoot();
      const script = path.join(
        REPO_ROOT,
        "AstroApp",
        "scripts",
        "certify_pyodide_browser_boot.ts",
      );
      assertInvariant(fs.existsSync(script), "browser boot script missing");

      const result = spawnSync(
        process.platform === "win32" ? "npx.cmd" : "npx",
        ["tsx", script, "--bundle-root", root],
        {
          cwd: path.join(REPO_ROOT, "AstroApp"),
          encoding: "utf8",
          env: process.env,
          shell: process.platform === "win32",
        },
      );
      const out = `${result.stdout || ""}\n${result.stderr || ""}`;
      if (result.status !== 0) {
        if (/No supported Chromium|playwright|browser executable/i.test(out)) {
          throw new Error(`SKIP: no Chromium/Edge available (${out.trim().slice(0, 200)})`);
        }
        throw new Error(`browser boot failed (exit ${result.status}): ${out.trim().slice(0, 800)}`);
      }
      assertInvariant(
        /PYODIDE_BROWSER_BOOT_OK/.test(out),
        "expected PYODIDE_BROWSER_BOOT_OK in browser boot output",
      );
    }),
  ];
}
