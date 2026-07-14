/**
 * OBS-3DE — Eager runtime bundle bootstrap for certified shells.
 */

import { useEffect, useState, type ReactNode } from "react";
import { ActivityIndicator, StyleSheet, Text, View } from "react-native";

import { STAGE, stageBegin, stageFail, stagePass } from "@/runtime/stageLog";
import {
  bootstrapAndInitializeRuntime,
  RUNTIME_BOOTSTRAP_FAILED,
} from "@/runtime/bootstrap/RuntimeBootstrap";
import {
  getRuntimeExecutionPolicy,
  requiresResolvedRuntimeBundle,
} from "@/runtime/bootstrap/RuntimeExecutionPolicy";

type RuntimeBootstrapProviderProps = {
  children: ReactNode;
};

export function RuntimeBootstrapProvider({ children }: RuntimeBootstrapProviderProps) {
  const [ready, setReady] = useState(() => !requiresResolvedRuntimeBundle());
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    void (async () => {
      const started = Date.now();
      stageBegin(STAGE.BOOTSTRAP);
      console.log("[Orae] Android/Expo runtime bootstrap begin");
      try {
        await bootstrapAndInitializeRuntime();
        if (!cancelled) {
          console.log(
            `[Orae] Android/Expo runtime bootstrap OK in ${Date.now() - started}ms`,
          );
          stagePass(STAGE.BOOTSTRAP, `${Date.now() - started}ms`);
          stagePass(STAGE.RENDER_UI, "bootstrap children unblocked");
          setReady(true);
          setError(null);
        }
      } catch (bootstrapError) {
        if (cancelled) {
          return;
        }
        const message =
          bootstrapError instanceof Error ? bootstrapError.message : String(bootstrapError);
        console.error("[Orae] Android/Expo runtime bootstrap FAILED", message);
        stageFail(STAGE.BOOTSTRAP, message);
        if (requiresResolvedRuntimeBundle()) {
          setError(message);
          setReady(false);
          return;
        }
        setReady(true);
        setError(null);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, []);

  if (error && requiresResolvedRuntimeBundle()) {
    return (
      <View style={styles.center}>
        <Text style={styles.title}>{RUNTIME_BOOTSTRAP_FAILED}</Text>
        <Text style={styles.detail}>{error}</Text>
      </View>
    );
  }

  if (!ready && requiresResolvedRuntimeBundle()) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color="#6cf" />
        <Text style={styles.detail}>Initializing runtime bundle…</Text>
      </View>
    );
  }

  return children;
}

const styles = StyleSheet.create({
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#000000",
    padding: 24,
    gap: 12,
  },
  title: {
    color: "#ff6b6b",
    fontSize: 16,
    fontWeight: "600",
    textAlign: "center",
  },
  detail: {
    color: "#cccccc",
    fontSize: 13,
    textAlign: "center",
  },
});

/** Test hook — whether bootstrap provider would block certified startup. */
export function isCertifiedBootstrapRequired(): boolean {
  return getRuntimeExecutionPolicy() === "certified";
}
