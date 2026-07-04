import { StyleSheet, Text, View } from "react-native";

import { useAevaraCertification } from "@/hooks/useAevaraCertification";
import type { TargetEnvironment } from "@/engine/certification/aevaraCertificationPolicy";
import { aevaraFontSize } from "@/lib/presentation/aevaraPresentationContract";

const TARGET_ORDER: TargetEnvironment[] = ["node", "expo-web", "static", "tauri"];

function colorStyle(color: "green" | "yellow" | "red") {
  if (color === "green") return styles.green;
  if (color === "yellow") return styles.yellow;
  return styles.red;
}

export function CertificationSnapshotPanel() {
  const { snapshot, loading, error } = useAevaraCertification();

  if (loading) {
    return (
      <View style={styles.panel}>
        <Text style={styles.heading}>Certification Snapshot (Phase 4)</Text>
        <Text style={styles.meta}>Observational only — not a startup gate</Text>
        <Text style={styles.muted}>Collecting certification snapshot…</Text>
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.panel}>
        <Text style={styles.heading}>Certification Snapshot (Phase 4)</Text>
        <Text style={styles.fail}>Error: {error}</Text>
      </View>
    );
  }

  if (!snapshot) {
    return null;
  }

  return (
    <View style={styles.panel}>
      <Text style={styles.heading}>Certification Snapshot (Phase 4)</Text>
      <Text style={styles.meta}>Observational only — not a startup gate</Text>
      <Text style={styles.detail}>Current host: {snapshot.currentTarget}</Text>
      <Text style={styles.detail}>Attestation: {snapshot.attestationTimestamp}</Text>

      {TARGET_ORDER.map((target) => {
        const status = snapshot.targets[target];
        const summary = snapshot.summaries[target];
        return (
          <View key={target} style={styles.targetBlock}>
            <Text style={styles.targetTitle}>{target}</Text>
            <Text style={[styles.statusLabel, colorStyle(summary.color)]}>
              {summary.statusLabel}
              {status.certified ? " ✓" : ""}
            </Text>
            <Text style={styles.detail}>
              L0 {status.levelStatus.artifact} · L1 {status.levelStatus.runtime} · L2{" "}
              {status.levelStatus.oracle}
            </Text>
            <Text style={styles.detail}>
              C-A {status.capabilityStatus["C-A"]} · C-B {status.capabilityStatus["C-B"]}
            </Text>
            {status.missing.length > 0 ? (
              <View style={styles.missingBox}>
                {status.missing.map((item) => (
                  <Text key={item} style={styles.missingLine}>
                    • {item}
                  </Text>
                ))}
              </View>
            ) : (
              <Text style={styles.ok}>All policy requirements satisfied for this target.</Text>
            )}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  panel: {
    marginTop: 20,
    padding: 12,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: "#222",
    backgroundColor: "#0a0a0a",
  },
  heading: { color: "#fff", fontSize: 16, fontWeight: "700", marginBottom: 4 },
  meta: { color: "#666", fontSize: aevaraFontSize("variable"), marginBottom: 12 },
  detail: { color: "#888", fontSize: 11, fontFamily: "monospace", marginBottom: 4 },
  targetBlock: {
    marginTop: 12,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: "#1a1a1a",
  },
  targetTitle: { color: "#8af", fontSize: 13, fontWeight: "700", marginBottom: 4 },
  statusLabel: { fontSize: 14, fontWeight: "700", marginBottom: 6 },
  green: { color: "#6f6" },
  yellow: { color: "#fa0" },
  red: { color: "#f66" },
  ok: { color: "#6a6", fontSize: 12 },
  fail: { color: "#f66", fontSize: 12 },
  muted: { color: "#888", fontSize: 12 },
  missingBox: { marginTop: 6 },
  missingLine: { color: "#faa", fontSize: 11, marginBottom: 2 },
});
