import { StyleSheet, Text, View } from "react-native";

import { useAevaraCertification } from "@/hooks/useAevaraCertification";
import type { GateDecision } from "@/engine/certification/aevaraRuntimeGate";
import type { TargetEnvironment } from "@/engine/certification/aevaraCertificationPolicy";
import { aevaraFontSize } from "@/lib/presentation/aevaraPresentationContract";

const TARGET_ORDER: TargetEnvironment[] = ["node", "expo-web", "static", "tauri"];

function decisionLabel(decision: GateDecision): string {
  switch (decision) {
    case "ALLOW":
      return "ALLOW";
    case "ALLOW_WITH_WARNINGS":
      return "ALLOW (Warnings)";
    case "BLOCK_ELIGIBLE":
      return "Would Be Blocked (Future)";
  }
}

function decisionStyle(decision: GateDecision) {
  switch (decision) {
    case "ALLOW":
      return styles.allow;
    case "ALLOW_WITH_WARNINGS":
      return styles.warn;
    case "BLOCK_ELIGIBLE":
      return styles.block;
  }
}

export function RuntimeGatePreviewPanel() {
  const { snapshot, loading, error } = useAevaraCertification();

  if (loading) {
    return (
      <View style={styles.panel}>
        <Text style={styles.heading}>Runtime Gate Preview (Phase 4 Step 3)</Text>
        <Text style={styles.meta}>Simulation only — enforcement is NOT active</Text>
        <Text style={styles.muted}>Computing gate preview…</Text>
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.panel}>
        <Text style={styles.heading}>Runtime Gate Preview (Phase 4 Step 3)</Text>
        <Text style={styles.fail}>Error: {error}</Text>
      </View>
    );
  }

  if (!snapshot) {
    return null;
  }

  return (
    <View style={styles.panel}>
      <Text style={styles.heading}>Runtime Gate Preview (Phase 4 Step 3)</Text>
      <Text style={styles.meta}>Simulation only — enforcement is NOT active</Text>
      <Text style={styles.detail}>
        Answers: &quot;If enforcement existed today, what would happen?&quot;
      </Text>

      {TARGET_ORDER.map((target) => {
        const gate = snapshot.gatePreviews[target];
        const preview = gate.gatePreview;
        return (
          <View key={target} style={styles.targetBlock}>
            <Text style={styles.targetTitle}>{target}</Text>
            <Text style={[styles.decision, decisionStyle(preview.decision)]}>
              {decisionLabel(preview.decision)}
            </Text>
            <Text style={styles.detail}>Future: {preview.futureBehavior}</Text>
            <Text style={styles.explanation}>{preview.explanation}</Text>
            {gate.missing.length > 0 ? (
              <View style={styles.missingBox}>
                <Text style={styles.missingTitle}>Missing requirements (informational)</Text>
                {gate.missing.map((item) => (
                  <Text key={item} style={styles.missingLine}>
                    • {item}
                  </Text>
                ))}
              </View>
            ) : null}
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
  decision: { fontSize: 14, fontWeight: "700", marginBottom: 6 },
  allow: { color: "#6f6" },
  warn: { color: "#fa0" },
  block: { color: "#f66" },
  explanation: { color: "#aaa", fontSize: 12, marginBottom: 4 },
  fail: { color: "#f66", fontSize: 12 },
  muted: { color: "#888", fontSize: 12 },
  missingBox: { marginTop: 6 },
  missingTitle: { color: "#888", fontSize: 11, marginBottom: 4 },
  missingLine: { color: "#faa", fontSize: 11, marginBottom: 2 },
});
