/**
 * Capability projections from RuntimeHealth — Phase R-4C (frozen R-4B).
 *
 * No execution probes; health-derived only.
 */

import type { CapabilityStatus } from "@/engine/attestation/types";
import {
  CAPABILITY_TIER_A,
  CAPABILITY_TIER_B,
} from "@/engine/attestation/capabilities";
import type { BackendHealth } from "@/engine/runtime/backends/types";
import type { RuntimeHealth } from "@/engine/runtime/kernel/RuntimeStatus";

function backendToCapability(backend: BackendHealth): CapabilityStatus {
  if (backend.status === "ok") {
    return "ok";
  }
  if (backend.status === "failed") {
    return "error";
  }
  return "unavailable";
}

function aggregateHealthCapability(health: RuntimeHealth): CapabilityStatus {
  if (health.status === "ok") {
    return "ok";
  }
  if (health.status === "failed") {
    return "error";
  }
  return "unavailable";
}

/** Project attestation capability map from operational runtime truth. */
export function projectCapabilities(
  health: RuntimeHealth,
): Record<string, CapabilityStatus> {
  const calendar = backendToCapability(health.backends.calendar);
  const cosmology = backendToCapability(health.backends.cosmology);
  const healthCap = aggregateHealthCapability(health);

  const capabilities: Record<string, CapabilityStatus> = {};

  for (const key of Object.keys(CAPABILITY_TIER_A)) {
    capabilities[key] = calendar;
  }
  for (const key of Object.keys(CAPABILITY_TIER_B)) {
    if (key === "health") {
      capabilities[key] = healthCap;
    } else if (key === "cosmology.live") {
      capabilities[key] = cosmology;
    }
  }

  return capabilities;
}
