/**
 * Offline runtime enforcement without React Native deps (Phase 25.C5).
 * Used by Node parity tests and mobile runtime.
 */

export const OFFLINE_VIOLATION = "Offline runtime violation: network access forbidden";

export function isOfflineRuntimeMode(): boolean {
  const env = process.env.EXPO_PUBLIC_RUNTIME_MODE;
  return env === "wasm" || env === "release";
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

function isRemoteUrl(input: RequestInfo | URL): boolean {
  const raw =
    typeof input === "string"
      ? input
      : input instanceof URL
        ? input.href
        : input.url;
  return /^https?:\/\//i.test(raw);
}

export function installOfflineFetchGuard(): void {
  if (offlineGuardInstalled || typeof globalThis.fetch !== "function") {
    return;
  }
  originalFetch = globalThis.fetch.bind(globalThis);
  globalThis.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
    if (isOfflineRuntimeMode() && isRemoteUrl(input)) {
      throw new Error(
        `${OFFLINE_VIOLATION}: fetch() to remote URL blocked in ${process.env.EXPO_PUBLIC_RUNTIME_MODE} mode`,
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
