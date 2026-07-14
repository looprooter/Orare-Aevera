/**
 * R-2 — Permanent HostBridge message protocol (RN ↔ WebView).
 *
 * No direct object sharing. Every scientific command is message-driven.
 */

export const HOST_PROTOCOL_VERSION = 1 as const;

export type HostLifecycleState =
  | "unattached"
  | "initializing"
  | "ready"
  | "busy"
  | "idle"
  | "failed"
  | "shutdown";

export type HostCommand =
  | "host.ping"
  | "host.init"
  | "host.status"
  | "host.shutdown"
  | "cosmology.execute"
  | "run_python";

export type HostInitPayload = {
  /** Trailing-slash file:// or https indexURL for Pyodide. */
  indexURL: string;
  /** file:// or https URL to cosmology_bundle.zip */
  cosmologyBundleURL: string;
  /** Optional Runtime Bundle id for logging / identity checks. */
  bundleId?: string;
};

export type CosmologyExecutePayload = {
  op: string;
  params?: Record<string, unknown>;
};

export type HostRequest = {
  protocol: typeof HOST_PROTOCOL_VERSION;
  id: number;
  command: HostCommand;
  payload?: Record<string, unknown> | HostInitPayload | CosmologyExecutePayload;
};

export type HostResponse = {
  protocol: typeof HOST_PROTOCOL_VERSION;
  id: number;
  success: boolean;
  result?: unknown;
  error?: string;
};

/** Fire-and-forget events from the WebView (no correlating RN request). */
export type HostEvent = {
  protocol: typeof HOST_PROTOCOL_VERSION;
  type: "lifecycle" | "log";
  state?: HostLifecycleState;
  detail?: string;
  level?: "info" | "warn" | "error";
  message?: string;
};

export type HostInboundMessage = HostResponse | HostEvent;

export function isHostResponse(message: HostInboundMessage): message is HostResponse {
  return typeof (message as HostResponse).id === "number" && "success" in message;
}

export function isHostEvent(message: HostInboundMessage): message is HostEvent {
  return typeof (message as HostEvent).type === "string" && !("success" in message);
}

export function parseHostInbound(raw: string): HostInboundMessage | null {
  try {
    const parsed = JSON.parse(raw) as HostInboundMessage;
    if (!parsed || typeof parsed !== "object") {
      return null;
    }
    if ((parsed as { protocol?: number }).protocol !== HOST_PROTOCOL_VERSION) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}
