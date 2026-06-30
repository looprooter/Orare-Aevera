/**
 * Offline runtime enforcement without React Native deps (Phase 25.C5 / 26B).
 * Used by Node parity tests and mobile runtime.
 */

export const OFFLINE_VIOLATION = "Offline runtime violation: network access forbidden";

const EMBEDDED_SHELL_HOSTS = new Set(["tauri.localhost", "ipc.localhost", "asset.localhost"]);

const ASSET_PATH_PREFIXES = ["/assets/", "/wasm/", "/static/"];

function resolveRuntimeMode(): string | undefined {
  return process.env.EXPO_PUBLIC_RUNTIME_MODE;
}

export function isOfflineRuntimeMode(): boolean {
  const mode = resolveRuntimeMode();
  return mode === "wasm" || mode === "release";
}

export function assertOfflineEnv(caller = "runtime"): void {
  if (!isOfflineRuntimeMode()) {
    return;
  }
  const apiUrl = process.env.EXPO_PUBLIC_API_URL ?? process.env.EXPO_PUBLIC_COSMIC_API_URL;
  if (apiUrl) {
    throw new Error(`${OFFLINE_VIOLATION}: ${caller} detected EXPO_PUBLIC_API_URL in offline mode`);
  }
}

let offlineGuardInstalled = false;
let originalFetch: typeof fetch | null = null;

function fetchTargetUrl(input: RequestInfo | URL): string {
  if (typeof input === "string") {
    return input;
  }
  if (input instanceof URL) {
    return input.href;
  }
  return input.url;
}

function pageLocationHref(): string | undefined {
  if (typeof globalThis.window === "undefined") {
    return undefined;
  }
  return globalThis.window.location?.href;
}

function isLocalShellHost(hostname: string): boolean {
  return EMBEDDED_SHELL_HOSTS.has(hostname.toLowerCase());
}

function isBundledAssetPath(pathname: string): boolean {
  return ASSET_PATH_PREFIXES.some((prefix) => pathname.startsWith(prefix));
}

/**
 * True when offline mode must block this fetch (external network only).
 * Exported for Tauri embedded-asset regression tests.
 */
export function isBlockedOfflineRequest(input: RequestInfo | URL): boolean {
  const raw = fetchTargetUrl(input);
  const base = pageLocationHref() ?? "https://tauri.localhost/";

  let parsed: URL;
  try {
    parsed = new URL(raw, base);
  } catch {
    return true;
  }

  const pageHref = pageLocationHref();
  const isLocalAsset =
    (pageHref != null && parsed.origin === new URL(pageHref).origin) ||
    isLocalShellHost(parsed.hostname);

  if (isBundledAssetPath(parsed.pathname) || isLocalAsset) {
    return false;
  }

  const scheme = parsed.protocol.toLowerCase();
  if (
    scheme === "tauri:" ||
    scheme === "asset:" ||
    scheme === "file:" ||
    scheme === "blob:" ||
    scheme === "data:" ||
    scheme === "ipc:"
  ) {
    return false;
  }

  const isRemoteHttp = (scheme === "http:" || scheme === "https:") && !isLocalAsset;
  return isRemoteHttp;
}

export function installOfflineFetchGuard(): void {
  if (offlineGuardInstalled || typeof globalThis.fetch !== "function") {
    return;
  }
  originalFetch = globalThis.fetch.bind(globalThis);
  globalThis.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
    if (isOfflineRuntimeMode() && isBlockedOfflineRequest(input)) {
      throw new Error(
        `${OFFLINE_VIOLATION}: fetch() to remote URL blocked in ${resolveRuntimeMode() ?? "production"} mode`,
      );
    }
    return originalFetch!(input, init);
  }) as typeof fetch;
  offlineGuardInstalled = true;
}

export function uninstallOfflineFetchGuardForTests(): void {
  if (originalFetch) {
    globalThis.fetch = originalFetch;
  }
  offlineGuardInstalled = false;
  originalFetch = null;
}

export function getOfflineViolationMessage(): string {
  return OFFLINE_VIOLATION;
}
