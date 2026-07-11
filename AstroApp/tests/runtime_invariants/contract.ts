/** Runtime Contract invariants — structural completeness (OBS-3G2 Phase 5). */

import fs from "node:fs";
import path from "node:path";

import {
  EXPECTED_CORE_FILES,
  PYODIDE_FORBIDDEN_DIRS,
  PYODIDE_FORBIDDEN_FILES,
  PYODIDE_INDEX_REQUIRED,
  REQUIRED_BUNDLE_DIRS,
  REQUIRED_BUNDLE_FILES,
} from "./contract_constants";
import { assertInvariant, type InvariantResult, runInvariant } from "./harness";
import { readText, REPO_ROOT, resolveInvariantBundleRoot } from "./paths";

export async function runContractInvariants(): Promise<InvariantResult[]> {
  const category = "Runtime Contract";
  return [
    await runInvariant(category, "Python contract remains single source of truth", () => {
      const contractPath = path.join(REPO_ROOT, "buildlib", "runtime_bundle_contract.py");
      const text = readText(contractPath);
      for (const name of PYODIDE_INDEX_REQUIRED) {
        assertInvariant(text.includes(`"${name}"`), `contract missing index member: ${name}`);
      }
      assertInvariant(
        !text.includes("PYODIDE_COMPAT_ALIASES"),
        "contract must not define PYODIDE_COMPAT_ALIASES",
      );
      assertInvariant(
        text.includes("PYODIDE_FORBIDDEN_FILES"),
        "contract must forbid retired compatibility files",
      );
    }),
    await runInvariant(category, "required files present in staged bundle", () => {
      const root = resolveInvariantBundleRoot();
      for (const rel of REQUIRED_BUNDLE_FILES) {
        assertInvariant(
          fs.existsSync(path.join(root, ...rel.split("/"))),
          `missing required file: ${rel}`,
        );
      }
    }),
    await runInvariant(category, "required directories present", () => {
      const root = resolveInvariantBundleRoot();
      for (const rel of REQUIRED_BUNDLE_DIRS) {
        const full = path.join(root, ...rel.split("/"));
        assertInvariant(fs.existsSync(full) && fs.statSync(full).isDirectory(), `missing dir: ${rel}`);
      }
    }),
    await runInvariant(category, "retired compatibility artifacts absent", () => {
      const root = resolveInvariantBundleRoot();
      const pyodide = path.join(root, "engines", "cosmology", "pyodide");
      for (const name of PYODIDE_FORBIDDEN_FILES) {
        assertInvariant(
          !fs.existsSync(path.join(pyodide, ...name.split("/"))),
          `retired compatibility file present: ${name}`,
        );
      }
      for (const name of PYODIDE_FORBIDDEN_DIRS) {
        assertInvariant(
          !fs.existsSync(path.join(pyodide, name)),
          `retired compatibility directory present: ${name}`,
        );
      }
    }),
    await runInvariant(category, "manifest core_files equals official index exactly", () => {
      const root = resolveInvariantBundleRoot();
      const manifest = JSON.parse(
        fs.readFileSync(path.join(root, "manifest.json"), "utf8"),
      ) as {
        engines: { cosmology: { interpreter: { core_files: string[] } } };
      };
      const core = manifest.engines.cosmology.interpreter.core_files;
      assertInvariant(
        JSON.stringify(core) === JSON.stringify([...EXPECTED_CORE_FILES]),
        `core_files must equal ${JSON.stringify(EXPECTED_CORE_FILES)}, got ${JSON.stringify(core)}`,
      );
    }),
    await runInvariant(category, "Python pyodide_manifest_core_files is index-only", () => {
      const contractPath = path.join(REPO_ROOT, "buildlib", "runtime_bundle_contract.py");
      const text = readText(contractPath);
      assertInvariant(
        text.includes("def pyodide_manifest_core_files"),
        "pyodide_manifest_core_files missing",
      );
      assertInvariant(
        !/for alias in contract\.pyodide_compat_aliases/.test(text),
        "core_files must not append compatibility aliases",
      );
    }),
    await runInvariant(category, "pyodide provenance lists index members only", () => {
      const root = resolveInvariantBundleRoot();
      const provenancePath = path.join(
        root,
        "engines",
        "cosmology",
        "pyodide",
        "pyodide_runtime_provenance.json",
      );
      assertInvariant(fs.existsSync(provenancePath), "provenance missing");
      const provenance = JSON.parse(fs.readFileSync(provenancePath, "utf8")) as {
        files?: Array<{ name?: string }>;
      };
      const names = (provenance.files || []).map((f) => f.name).filter(Boolean) as string[];
      assertInvariant(
        JSON.stringify(names.slice().sort()) ===
          JSON.stringify([...PYODIDE_INDEX_REQUIRED].slice().sort()),
        `provenance files must equal index members, got ${JSON.stringify(names)}`,
      );
    }),
    await runInvariant(category, "Node loader has no repair helpers", () => {
      const loader = path.join(
        REPO_ROOT,
        "AstroApp",
        "pyodide_bridge",
        "platform",
        "loadPyodide.node.ts",
      );
      const text = readText(loader);
      assertInvariant(
        !text.includes("ensureNodeBundleIndexLayout"),
        "ensureNodeBundleIndexLayout must be removed",
      );
      assertInvariant(
        text.includes("assertCanonicalNodeBundleIndex") || text.includes("INDEX_REQUIRED"),
        "Node loader must assert canonical layout",
      );
      assertInvariant(!/copyFile\(/.test(text), "Node loader must not copy/repair index files");
    }),
  ];
}
