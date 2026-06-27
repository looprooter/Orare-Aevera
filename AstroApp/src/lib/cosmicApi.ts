import Constants from "expo-constants";
import { Platform } from "react-native";

import type { CosmicStateResponse } from "@/types/cosmic";
import type { FieldMetadataRegistryResponse } from "@/types/fieldMetadata";
import type { CosmologyLiveResponse } from "@/types/cosmologyLive";
import type { ValidationSnapshotResponse } from "@/types/validation";

const FETCH_TIMEOUT_MS = 10_000;

/** Resolved API base URL (shown in UI for debugging). */
export function getApiBaseUrl(): string {
  const extra = Constants.expoConfig?.extra as { cosmicApiUrl?: string } | undefined;
  const env = extra?.cosmicApiUrl ?? process.env.EXPO_PUBLIC_COSMIC_API_URL;
  if (env && typeof env === "string") return env.replace(/\/$/, "");
  if (Platform.OS === "android") return "http://10.0.2.2:8000";
  return "http://localhost:8000";
}

async function fetchWithTimeout(url: string): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  try {
    return await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal: controller.signal,
    });
  } catch (e) {
    if (e instanceof Error && e.name === "AbortError") {
      throw new Error(
        `Timed out after ${FETCH_TIMEOUT_MS / 1000}s — phone cannot reach ${url}. ` +
          "Check: API running, same Wi‑Fi, .env LAN IP, VPN off, Windows firewall port 8000."
      );
    }
    const msg = e instanceof Error ? e.message : String(e);
    if (
      msg.includes("Network request failed") ||
      msg.includes("Failed to connect") ||
      msg.includes("fetch failed") ||
      msg.includes("canceled")
    ) {
      throw new Error(
        `Cannot reach Cosmic API at ${url}. ` +
          "Start the server from repo root: poetry run python -m api.server. " +
          "On a physical device, set EXPO_PUBLIC_COSMIC_API_URL in AstroApp/.env " +
          "to http://YOUR_PC_WIFI_IP:8000 and restart Expo (npx expo start -c)."
      );
    }
    throw e instanceof Error ? e : new Error(msg);
  } finally {
    clearTimeout(timer);
  }
}

export async function fetchCosmicState(t?: number): Promise<CosmicStateResponse> {
  const base = getApiBaseUrl();
  const url =
    t === undefined
      ? `${base}/state`
      : `${base}/state?t=${encodeURIComponent(String(t))}`;
  const res = await fetchWithTimeout(url);
  if (!res.ok) {
    throw new Error(`Cosmic API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<CosmicStateResponse>;
}

/** Phase 17B — COSMOLOGY UI pipeline (View Model only). */
export async function fetchCosmologyLive(t?: number): Promise<CosmologyLiveResponse> {
  const base = getApiBaseUrl();
  const url =
    t === undefined
      ? `${base}/cosmology/live`
      : `${base}/cosmology/live?t=${encodeURIComponent(String(t))}`;
  const res = await fetchWithTimeout(url);
  if (!res.ok) {
    throw new Error(`Cosmology live API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<CosmologyLiveResponse>;
}

/** Phase 17F — static field metadata registry (presentation only). */
export async function fetchFieldMetadataRegistry(): Promise<FieldMetadataRegistryResponse> {
  const res = await fetchWithTimeout(`${getApiBaseUrl()}/cosmology/metadata/fields`);
  if (!res.ok) {
    throw new Error(`Field metadata API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<FieldMetadataRegistryResponse>;
}

export async function fetchValidationSnapshot(
  snapshotId: string,
): Promise<ValidationSnapshotResponse> {
  const url = `${getApiBaseUrl()}/validation/snapshot/${encodeURIComponent(snapshotId)}`;
  const res = await fetchWithTimeout(url);
  if (!res.ok) {
    throw new Error(`Validation API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<ValidationSnapshotResponse>;
}
