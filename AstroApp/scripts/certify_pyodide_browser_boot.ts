/**
 * OBS-3G2 Phase 3B — Browser cold-boot certification for Pyodide indexURL.
 *
 * Serves the staged Runtime Bundle (or frontend export) over HTTP and boots
 * upstream loadPyodide({ indexURL }) in a real Chromium/Edge channel.
 *
 * Success prints: PYODIDE_BROWSER_BOOT_OK <version>
 * Failure exits non-zero with a specific reason.
 *
 * Usage (from AstroApp/):
 *   npx tsx scripts/certify_pyodide_browser_boot.ts
 *   npx tsx scripts/certify_pyodide_browser_boot.ts --root ../dist/artifacts/frontend
 */

import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ASTRO_APP = path.resolve(HERE, "..");
const REPO_ROOT = path.resolve(ASTRO_APP, "..");

const INDEX_REQUIRED = [
  "pyodide.js",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  "pyodide-lock.json",
] as const;

function parseArgs(argv: string[]): { serveRoot: string; indexRel: string } {
  let serveRoot = path.join(REPO_ROOT, "dist", "artifacts", "frontend");
  let indexRel = "assets/runtime_bundle/engines/cosmology/pyodide";
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--root" && argv[i + 1]) {
      serveRoot = path.resolve(argv[++i]!);
    } else if (argv[i] === "--index-rel" && argv[i + 1]) {
      indexRel = argv[++i]!.replace(/\\/g, "/").replace(/^\/+|\/+$/g, "");
    } else if (argv[i] === "--bundle-root" && argv[i + 1]) {
      // Serve parent of engines/ so URL is /engines/cosmology/pyodide/
      const bundleRoot = path.resolve(argv[++i]!);
      serveRoot = bundleRoot;
      indexRel = "engines/cosmology/pyodide";
    }
  }
  return { serveRoot, indexRel };
}

function contentType(filePath: string): string {
  if (filePath.endsWith(".js")) return "application/javascript; charset=utf-8";
  if (filePath.endsWith(".wasm")) return "application/wasm";
  if (filePath.endsWith(".json")) return "application/json; charset=utf-8";
  if (filePath.endsWith(".zip")) return "application/zip";
  if (filePath.endsWith(".html")) return "text/html; charset=utf-8";
  return "application/octet-stream";
}

function startStaticServer(root: string): Promise<{ port: number; close: () => Promise<void> }> {
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      try {
        const urlPath = decodeURIComponent((req.url || "/").split("?")[0] || "/");
        const rel = urlPath.replace(/^\/+/, "");
        const full = path.normalize(path.join(root, rel));
        if (!full.startsWith(path.normalize(root))) {
          res.writeHead(403);
          res.end("forbidden");
          return;
        }
        if (!fs.existsSync(full) || fs.statSync(full).isDirectory()) {
          res.writeHead(404);
          res.end("not found");
          return;
        }
        const data = fs.readFileSync(full);
        res.writeHead(200, {
          "Content-Type": contentType(full),
          "Content-Length": data.length,
          "Access-Control-Allow-Origin": "*",
        });
        res.end(data);
      } catch (e) {
        res.writeHead(500);
        res.end(String(e));
      }
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      if (!addr || typeof addr === "string") {
        reject(new Error("failed to bind static server"));
        return;
      }
      resolve({
        port: addr.port,
        close: () =>
          new Promise((res, rej) => {
            server.close((err) => (err ? rej(err) : res()));
          }),
      });
    });
    server.on("error", reject);
  });
}

async function loadPlaywright(): Promise<{
  chromium: {
    launch: (opts: {
      channel?: string;
      headless?: boolean;
    }) => Promise<{
      newPage: () => Promise<{
        goto: (url: string, opts?: { waitUntil?: string; timeout?: number }) => Promise<unknown>;
        waitForFunction: (
          fn: string | ((...args: unknown[]) => unknown),
          arg?: unknown,
          opts?: { timeout?: number },
        ) => Promise<{ jsonValue: () => Promise<unknown> }>;
        textContent: (sel: string) => Promise<string | null>;
      }>;
      close: () => Promise<void>;
    }>;
  };
}> {
  const require = createRequire(path.join(ASTRO_APP, "package.json"));
  try {
    return require("playwright-core");
  } catch {
    // Fall through to dynamic npx resolution via file URL import of installed package.
  }
  // Attempt resolve from repo node_modules after optional install path.
  const candidates = [
    path.join(ASTRO_APP, "node_modules", "playwright-core"),
    path.join(REPO_ROOT, "node_modules", "playwright-core"),
  ];
  for (const c of candidates) {
    if (fs.existsSync(path.join(c, "index.js")) || fs.existsSync(path.join(c, "package.json"))) {
      return import(pathToFileURL(path.join(c, "index.js")).href) as Promise<never>;
    }
  }
  throw new Error(
    "playwright-core not installed — run: cd AstroApp && npm install --no-save playwright-core",
  );
}

async function main(): Promise<void> {
  const { serveRoot, indexRel } = parseArgs(process.argv.slice(2));
  const pyodideDir = path.join(serveRoot, ...indexRel.split("/"));

  if (!fs.existsSync(serveRoot)) {
    throw new Error(`serve root missing: ${serveRoot}`);
  }
  for (const name of INDEX_REQUIRED) {
    const p = path.join(pyodideDir, name);
    if (!fs.existsSync(p)) {
      throw new Error(`Pyodide index contract missing before boot: ${name}`);
    }
  }

  const smokeHtml = `<!doctype html><html><body><pre id="out">booting...</pre>
<script type="module">
const out = document.getElementById('out');
const indexURL = '/${indexRel}/';
try {
  const s = document.createElement('script');
  s.src = indexURL + 'pyodide.js';
  await new Promise((res, rej) => {
    s.onload = res;
    s.onerror = () => rej(new Error('Failed to load pyodide.js from ' + s.src));
    document.head.appendChild(s);
  });
  if (typeof loadPyodide !== 'function') {
    throw new Error('loadPyodide is not a function after script load');
  }
  const py = await loadPyodide({ indexURL });
  const v = py.runPython('import sys; sys.version.split()[0]');
  out.textContent = 'PYODIDE_BROWSER_BOOT_OK ' + v;
} catch (e) {
  out.textContent = 'FAIL ' + (e && e.message ? e.message : String(e));
}
</script></body></html>`;

  const smokePath = path.join(serveRoot, ".orae_pyodide_boot_smoke.html");
  fs.writeFileSync(smokePath, smokeHtml, "utf8");

  const server = await startStaticServer(serveRoot);
  const url = `http://127.0.0.1:${server.port}/.orae_pyodide_boot_smoke.html`;

  let browser: { close: () => Promise<void> } | null = null;
  try {
    const { chromium } = await loadPlaywright();
    const channels = ["msedge", "chrome", "chromium"];
    let lastErr: unknown;
    for (const channel of channels) {
      try {
        browser = await chromium.launch({ channel, headless: true });
        break;
      } catch (e) {
        lastErr = e;
      }
    }
    if (!browser) {
      // Last resort: default chromium (may require install).
      try {
        browser = await chromium.launch({ headless: true });
      } catch {
        throw new Error(
          `browser cold-boot failed to launch Chromium/Edge/Chrome: ${
            lastErr instanceof Error ? lastErr.message : String(lastErr)
          }`,
        );
      }
    }

    const page = await (browser as { newPage: () => Promise<never> }).newPage();
    await page.goto(url, { waitUntil: "domcontentloaded", timeout: 60_000 });
    await page.waitForFunction(
      `(() => {
        const t = document.getElementById('out')?.textContent || '';
        return t.startsWith('PYODIDE_BROWSER_BOOT_OK') || t.startsWith('FAIL');
      })()`,
      undefined,
      { timeout: 120_000 },
    );
    const text = (await page.textContent("#out"))?.trim() || "";
    if (!text.startsWith("PYODIDE_BROWSER_BOOT_OK")) {
      throw new Error(`browser cold-boot failed: ${text || "empty output"}`);
    }
    console.log(text);
  } finally {
    if (browser) await browser.close();
    await server.close();
    try {
      fs.unlinkSync(smokePath);
    } catch {
      /* ignore */
    }
  }
}

main().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  console.error(`PYODIDE_BROWSER_BOOT_FAIL: ${message}`);
  process.exit(1);
});
