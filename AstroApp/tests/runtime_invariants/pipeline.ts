/** Build pipeline order invariants — static source checks only. */

import path from "node:path";

import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import { readText, REPO_ROOT } from "./paths";

function assertOrder(haystack: string, markers: string[], label: string): void {
  let cursor = -1;
  for (const marker of markers) {
    const idx = haystack.indexOf(marker, cursor + 1);
    assertInvariant(idx >= 0, `${label}: missing marker ${marker}`);
    assertInvariant(idx > cursor, `${label}: order violation around ${marker}`);
    cursor = idx;
  }
}

export async function runPipelineInvariants(): Promise<InvariantResult[]> {
  const category = "Build Pipeline";
  const buildProject = readText(path.join(REPO_ROOT, "scripts", "build", "build_project.py"));
  const runtimeBundle = readText(path.join(REPO_ROOT, "buildlib", "runtime_bundle.py"));

  return [
    await runInvariant(category, "assemble → stage → certify → browser → artifacts → OK", () => {
      assertOrder(
        buildProject,
        [
          "assemble_runtime_bundle(rebuild=True)",
          "stage_all_shell_bundles()",
          'AstroApp" / "scripts" / "certify_runtime.py"',
          'scripts" / "certify_pyodide_browser_boot.py"',
          "run_artifact_validation()",
          "BUILD_PROJECT_OK",
        ],
        "build_project.py",
      );
    }),
    await runInvariant(category, "assemble validates contract before bind_witnesses", () => {
      assertOrder(
        runtimeBundle,
        [
          "validate_runtime_bundle_contract(self.bundle_root, require_witness=False)",
          "self.bind_witnesses()",
        ],
        "runtime_bundle.py assemble",
      );
      // bind_witnesses itself re-validates then writes witness.
      const bindIdx = runtimeBundle.indexOf("def bind_witnesses");
      assertInvariant(bindIdx >= 0, "bind_witnesses missing");
      const bindBody = runtimeBundle.slice(bindIdx, bindIdx + 2500);
      assertInvariant(
        bindBody.includes("validate_runtime_bundle_contract(self.bundle_root, require_witness=False)"),
        "bind_witnesses must validate contract before hashing",
      );
    }),
    await runInvariant(category, "certification not skipped by default", () => {
      assertInvariant(
        buildProject.includes('ORAE_SKIP_CERTIFY'),
        "ORAE_SKIP_CERTIFY gate missing",
      );
      assertInvariant(
        /certify_enabled = os\.environ\.get\("ORAE_SKIP_CERTIFY"/.test(buildProject),
        "certify_enabled must default from ORAE_SKIP_CERTIFY only",
      );
    }),
    await runInvariant(category, "invariants suite not wired into build_project", () => {
      assertInvariant(
        !buildProject.includes("runtime_invariants"),
        "runtime invariants must not run during normal builds",
      );
    }),
  ];
}
