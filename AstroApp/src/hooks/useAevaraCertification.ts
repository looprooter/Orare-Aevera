import { useCallback, useEffect, useState } from "react";

import {
  collectCertificationSnapshot,
  type CertificationSnapshot,
} from "@/engine/certification/collectCertificationSnapshot";

export function useAevaraCertification(): {
  snapshot: CertificationSnapshot | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
} {
  const [snapshot, setSnapshot] = useState<CertificationSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const next = await collectCertificationSnapshot();
      setSnapshot(next);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { snapshot, loading, error, refresh };
}
