/**
 * Phase 5D — single UI truth binding for attestation + certification + gate.
 * Presentation layer only; does not alter runtime execution.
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
  collectCertificationSnapshot,
  type CertificationSnapshot,
} from "@/engine/certification/collectCertificationSnapshot";
import type { TargetEnvironment } from "@/engine/certification/aevaraCertificationPolicy";
import type { CertificationTargetGate } from "@/engine/certification/collectCertificationSnapshot";
import {
  attestationSummaryLine,
  bannerFromAttestation,
} from "@/lib/presentation/runtimeTruthLabels";

export type RuntimeTruthState = {
  attestation: RuntimeAttestation | null;
  snapshot: CertificationSnapshot | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  /** L2 oracle pass — projection for legacy engineReady consumers */
  oracleExecuting: boolean | null;
  currentHostGate: CertificationTargetGate | null;
  banner: { title: string; detail: string } | null;
  summaryLine: string | null;
};

const RuntimeTruthContext = createContext<RuntimeTruthState | null>(null);

export function RuntimeTruthProvider({ children }: { children: ReactNode }) {
  const [attestation, setAttestation] = useState<RuntimeAttestation | null>(null);
  const [snapshot, setSnapshot] = useState<CertificationSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const next = await collectCertificationSnapshot();
      setAttestation(next.attestation);
      setSnapshot(next);
    } catch (e: unknown) {
      setAttestation(null);
      setSnapshot(null);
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

    return {
      attestation,
      snapshot,
      loading,
      error,
      refresh,
      oracleExecuting: attestation ? attestation.levels.oracle === "pass" : null,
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
  }, [attestation, snapshot, loading, error, refresh]);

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
