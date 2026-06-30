/**
 * Tauri embedded-asset offline guard regression tests.
 * Run: npm run test:offline-guard (from AstroApp/)
 */

process.env.EXPO_PUBLIC_RUNTIME_MODE = "release";

import {
  getOfflineViolationMessage,
  installOfflineFetchGuard,
  isBlockedOfflineRequest,
  uninstallOfflineFetchGuardForTests,
} from "../src/engine/offlineGuardCore";

const TAURI_PAGE = "https://tauri.localhost/index.html";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function withTauriWindow<T>(fn: () => T): T {
  const previous = globalThis.window;
  const origin = new URL(TAURI_PAGE).origin;
  (globalThis as { window?: Window }).window = {
    location: { href: TAURI_PAGE, origin },
  } as Window;
  try {
    return fn();
  } finally {
    if (previous === undefined) {
      delete (globalThis as { window?: Window }).window;
    } else {
      globalThis.window = previous;
    }
  }
}

function testClassification(): void {
  withTauriWindow(() => {
    assert(
      !isBlockedOfflineRequest("https://tauri.localhost/assets/wasm/engine.wasm"),
      "tauri.localhost WASM asset must be allowed",
    );
    assert(!isBlockedOfflineRequest("/wasm/engine.wasm"), "/wasm/engine.wasm must be allowed");
    assert(
      isBlockedOfflineRequest("https://api.openai.com/v1"),
      "external API must be blocked",
    );
    assert(
      isBlockedOfflineRequest("http://127.0.0.1:8000/health"),
      "loopback dev API must be blocked",
    );
    assert(
      !isBlockedOfflineRequest(`${new URL(TAURI_PAGE).origin}/assets/wasm/engine.wasm`),
      "same-origin /assets path must be allowed",
    );
  });
}

async function testFetchGuardIntegration(): Promise<void> {
  withTauriWindow(() => {
    installOfflineFetchGuard();

    let remoteBlocked = false;
    try {
      void fetch("http://127.0.0.1:8000/health");
    } catch (error) {
      remoteBlocked =
        error instanceof Error && error.message.includes(getOfflineViolationMessage());
    }

    uninstallOfflineFetchGuardForTests();

    assert(remoteBlocked, "installed guard must block remote loopback fetch");
    assert(
      !isBlockedOfflineRequest("https://tauri.localhost/assets/wasm/engine.wasm"),
      "installed guard classification must allow tauri.localhost WASM",
    );
  });
}

async function main(): Promise<void> {
  console.log("Tauri offline guard asset tests...\n");
  testClassification();
  console.log("  ok offline request classification");
  await testFetchGuardIntegration();
  console.log("  ok fetch guard integration");
  console.log("\nOFFLINE_GUARD_TAURI_ASSETS_OK");
}

main().catch((error) => {
  console.error("\nOFFLINE_GUARD_TAURI_ASSETS_FAILED:", error);
  process.exit(1);
});
