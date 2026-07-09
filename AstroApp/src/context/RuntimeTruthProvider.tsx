/**
 * Phase 5D / R-4C — UI truth binding via RuntimeKernel projections.
 * Presentation orchestrator only; does not probe backends or execute runtime ops.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import type { RuntimeAttestation } from "@/engine/attestation/types";
import {
  buildCertificationSnapshot,
  type CertificationSnapshot,
} from "@/engine/certification/collectCertificationSnapshot";
import type { TargetEnvironment } from "@/engine/certification/aevaraCertificationPolicy";
import type { CertificationTargetGate } from "@/engine/certification/collectCertificationSnapshot";
import type { RuntimeHealth, RuntimeStatus } from "@/engine/runtime/public";
import {
  collectRuntimeTruth,
  projectRuntimeAttestation,
  projectEngineReady,
  projectOracleExecuting,
} from "@/engine/runtime/public";
import { getCachedEngineArtifacts } from "@/engine/resolveEngineArtifacts";
import {
  attestationSummaryLine,
  bannerFromAttestation,
} from "@/lib/presentation/runtimeTruthLabels";

export type RuntimeTruthState = {
  attestation: RuntimeAttestation | null;
  snapshot: CertificationSnapshot | null;
  runtimeStatus: RuntimeStatus | null;
  runtimeHealth: RuntimeHealth | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  /** Kernel-derived readiness projection for legacy consumers */
  oracleExecuting: boolean | null;
  /** Kernel-derived engine readiness projection */
  engineReady: boolean | null;
  currentHostGate: CertificationTargetGate | null;
  banner: { title: string; detail: string } | null;
  summaryLine: string | null;
};

const RuntimeTruthContext = createContext<RuntimeTruthState | null>(null);

export function RuntimeTruthProvider({ children }: { children: ReactNode }) {
  const [attestation, setAttestation] = useState<RuntimeAttestation | null>(null);
  const [snapshot, setSnapshot] = useState<CertificationSnapshot | null>(null);
  const [runtimeStatus, setRuntimeStatus] = useState<RuntimeStatus | null>(null);
  const [runtimeHealth, setRuntimeHealth] = useState<RuntimeHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const truth = await collectRuntimeTruth();
      const cached = getCachedEngineArtifacts();
      const projected = projectRuntimeAttestation(truth.status, truth.health, {
        artifactSource: cached?.source,
      });
      const nextSnapshot = buildCertificationSnapshot(projected);
      setRuntimeStatus(truth.status);
      setRuntimeHealth(truth.health);
      setAttestation(projected);
      setSnapshot(nextSnapshot);
    } catch (e: unknown) {
      setAttestation(null);
      setSnapshot(null);
      setRuntimeStatus(null);
      setRuntimeHealth(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const value = useMemo((): RuntimeTruthState => {
    const host = snapshot?.currentTarget;
    const currentHostGate =
      host && host !== "unknown" ? (snapshot?.gatePreviews[host as TargetEnvironment] ?? null) : null;

    const ca = attestation?.capabilities["calendar.now"];
    const cb = attestation?.capabilities.health;

    const oracleExecuting =
      runtimeStatus && runtimeHealth
        ? projectOracleExecuting(runtimeStatus, runtimeHealth)
        : null;
    const engineReady =
      runtimeStatus && runtimeHealth
        ? projectEngineReady(runtimeStatus, runtimeHealth)
        : null;

    return {
      attestation,
      snapshot,
      runtimeStatus,
      runtimeHealth,
      loading,
      error,
      refresh,
      oracleExecuting,
      engineReady,
      currentHostGate,
      banner: attestation ? bannerFromAttestation(attestation.levels) : null,
      summaryLine: attestation
        ? attestationSummaryLine({
            artifact: attestation.levels.artifact,
            runtime: attestation.levels.runtime,
            oracle: attestation.levels.oracle,
            ca,
            cb,
          })
        : null,
    };
  }, [attestation, snapshot, runtimeStatus, runtimeHealth, loading, error, refresh]);

  return (
    <RuntimeTruthContext.Provider value={value}>{children}</RuntimeTruthContext.Provider>
  );
}

export function useRuntimeTruth(): RuntimeTruthState {
  const ctx = useContext(RuntimeTruthContext);
  if (!ctx) {
    throw new Error("useRuntimeTruth must be used within RuntimeTruthProvider");
  }
  return ctx;
}

/** Optional access when provider is absent (tests). */
export function useRuntimeTruthOptional(): RuntimeTruthState | null {
  return useContext(RuntimeTruthContext);
}
