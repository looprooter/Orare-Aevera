/**
 * Query installed/staged engine.wasm for Windows installer validation (read-only).
 * Usage: tsx tests/windows/query_installed_wasm.ts <wasmPath> [vectorsJsonPath]
 */

import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  executeWasmQuery,
  instantiateWasmEngine,
} from "../../src/engine/wasmEngineCore";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const DEFAULT_VECTORS = path.join(REPO_ROOT, "tests/windows/windows_installer_validation_vectors.json");

function envelopeHash(raw: string): string {
  const envelope = JSON.parse(raw) as Record<string, unknown>;
  const canonical = JSON.stringify(envelope, Object.keys(envelope).sort());
  return createHash("sha256").update(canonical).digest("hex");
}

async function main(): Promise<void> {
  const wasmPath = process.argv[2];
  const vectorsPath = process.argv[3] ?? DEFAULT_VECTORS;
  if (!wasmPath || !fs.existsSync(wasmPath)) {
    throw new Error(`missing wasm path: ${wasmPath ?? "(none)"}`);
  }

  const vectors = JSON.parse(fs.readFileSync(vectorsPath, "utf8")) as {
    test_vectors: Array<{
      id: string;
      op: string;
      params?: Record<string, unknown>;
      expect_error?: string;
      expect_reason_code?: string;
    }>;
  };

  const bytes = fs.readFileSync(wasmPath);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const instance = await instantiateWasmEngine(buffer);

  const results = [];
  for (const vector of vectors.test_vectors) {
    const wire = JSON.stringify({ op: vector.op, params: vector.params ?? {} });
    const raw = executeWasmQuery(instance, wire);
    const envelope = JSON.parse(raw) as {
      status?: string;
      error?: string;
      error_details?: { reason_code?: string };
    };
    results.push({
      id: vector.id,
      op: vector.op,
      params: vector.params ?? {},
      status: envelope.status,
      error: envelope.error,
      reason_code: envelope.error_details?.reason_code,
      envelope_hash: envelopeHash(raw),
      expect_error: vector.expect_error,
      expect_reason_code: vector.expect_reason_code,
    });
  }

  console.log(JSON.stringify({ wasm_path: wasmPath, wasm_sha256: sha256File(wasmPath), results }, null, 2));
}

function sha256File(filePath: string): string {
  const data = fs.readFileSync(filePath);
  return createHash("sha256").update(data).digest("hex");
}

main().catch((error) => {
  console.error("query_installed_wasm FAILED:", error);
  process.exit(1);
});
