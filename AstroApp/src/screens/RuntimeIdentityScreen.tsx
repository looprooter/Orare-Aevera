import { ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useEffect, useState } from "react";

import {
  collectRuntimeIdentityReport,
  type RuntimeIdentityReport,
} from "@/platform/runtimeIdentity";
import { ArtifactPolicyPanel } from "@/components/diagnostics/ArtifactPolicyPanel";
import { CertificationSnapshotPanel } from "@/components/diagnostics/CertificationSnapshotPanel";
import { RuntimeAttestationPanel } from "@/components/diagnostics/RuntimeAttestationPanel";
import { RuntimeGatePreviewPanel } from "@/components/diagnostics/RuntimeGatePreviewPanel";
import { resolveEngineArtifacts } from "@/engine/resolveEngineArtifacts";
import { aevaraFontSize } from "@/lib/presentation/aevaraPresentationContract";

function Row({ label, value }: { label: string; value: string | null | undefined }) {
  return (
    <View style={styles.row}>
      <Text style={styles.label}>{label}</Text>
      <Text style={styles.value} selectable>
        {value ?? "—"}
      </Text>
    </View>
  );
}

export default function RuntimeIdentityScreen() {
  const [report, setReport] = useState<RuntimeIdentityReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    resolveEngineArtifacts().catch(() => {
      /* policy layer records fatal WASM issues */
    });
    collectRuntimeIdentityReport()
      .then(setReport)
      .catch((e: unknown) => {
        setError(e instanceof Error ? e.message : String(e));
      });
  }, []);

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.content}>
        <Text style={styles.title}>Orae Aevara Bundle Diagnostics</Text>
        <Text style={styles.subtitle}>Crystallization — diagnostics only, not startup gate</Text>

        {error ? <Text style={styles.fail}>Error: {error}</Text> : null}

        {report ? (
          <>
            <Text
              style={[
                styles.cert,
                report.certification === "PASS" ? styles.pass : styles.fail,
              ]}
            >
              Bundle check: {report.certification}
            </Text>

            <Row label="Engine WASM SHA" value={report.engineWasmSha256} />
            <Row label="Aevara State WASM SHA" value={report.aevaraStateSha256} />
            <Row label="Engine Contract" value={report.engineContractVersion} />
            <Row label="Calendar Version" value={report.calendarVersion} />
            <Row label="Cosmology Version" value={report.cosmologyVersion} />
            <Row label="Frontend SHA (executing)" value={report.executingFrontendSha256} />
            <Row
              label="Authority Marker"
              value={report.authorityMarkerPresent ? "present" : "missing"}
            />
            <Row
              label="Legacy Symbols Absent"
              value={report.legacySymbolsAbsent ? "yes" : "no"}
            />

            {report.errors.length > 0 ? (
              <View style={styles.errorsBox}>
                <Text style={styles.errorsTitle}>Notes</Text>
                {report.errors.map((msg) => (
                  <Text key={msg} style={styles.errorLine}>
                    • {msg}
                  </Text>
                ))}
              </View>
            ) : null}

            <ArtifactPolicyPanel />
            <RuntimeAttestationPanel />
            <CertificationSnapshotPanel />
            <RuntimeGatePreviewPanel />
          </>
        ) : (
          <Text style={styles.loading}>Collecting bundle diagnostics…</Text>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#000" },
  content: { padding: 20, paddingBottom: 40 },
  title: { color: "#fff", fontSize: 20, fontWeight: "700", marginBottom: 4 },
  subtitle: { color: "#666", fontSize: aevaraFontSize("variable"), marginBottom: 16 },
  cert: { fontSize: 16, fontWeight: "700", marginBottom: 16 },
  pass: { color: "#6f6" },
  fail: { color: "#f66" },
  row: { marginBottom: 10 },
  label: { color: "#888", fontSize: 11, textTransform: "uppercase", letterSpacing: 0.6 },
  value: {
    color: "#ddd",
    fontSize: 12,
    fontFamily: "monospace",
    marginTop: 2,
  },
  errorsBox: {
    marginTop: 16,
    padding: 12,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: "#331111",
    backgroundColor: "#111",
  },
  errorsTitle: { color: "#f66", fontWeight: "600", marginBottom: 8 },
  errorLine: { color: "#faa", fontSize: 12, marginBottom: 4 },
  loading: { color: "#888" },
});
