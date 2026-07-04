import { StyleSheet, Text, View } from "react-native";

import { useRuntimeTruth } from "@/context/RuntimeTruthProvider";
import { CAPABILITY_TIER_A, CAPABILITY_TIER_B } from "@/engine/attestation";
import {
  labelArtifact,
  labelCapability,
  labelOracle,
  labelRuntime,
} from "@/lib/presentation/runtimeTruthLabels";
import { aevaraFontSize } from "@/lib/presentation/aevaraPresentationContract";

function LevelRow({ label, value }: { label: string; value: string }) {
  const tone =
    value.includes("PASS") || value.includes("OK") || value.includes("EXECUTING") || value.includes("INITIALIZED")
      ? styles.pass
      : value.includes("NOT") || value.includes("FAIL") || value.includes("ERROR")
        ? styles.fail
        : styles.muted;
  return (
    <View style={styles.row}>
      <Text style={styles.label}>{label}</Text>
      <Text style={[styles.value, tone]}>{value}</Text>
    </View>
  );
}

function CapabilityGroup({
  title,
  keys,
  capabilities,
  tier,
}: {
  title: string;
  keys: readonly string[];
  capabilities: Record<string, string>;
  tier: "C-A" | "C-B";
}) {
  return (
    <View style={styles.group}>
      <Text style={styles.groupTitle}>{title}</Text>
      {keys.map((key) => (
        <LevelRow
          key={key}
          label={key}
          value={labelCapability(capabilities[key] as "ok" | "unavailable" | "error" | undefined, tier)}
        />
      ))}
    </View>
  );
}

export function RuntimeAttestationPanel() {
  const { attestation, loading, error } = useRuntimeTruth();

  if (error) {
    return (
      <View style={styles.panel}>
        <Text style={styles.heading}>Runtime Attestation</Text>
        <Text style={styles.fail}>Attestation collection error: {error}</Text>
      </View>
    );
  }

  if (loading || !attestation) {
    return (
      <View style={styles.panel}>
        <Text style={styles.heading}>Runtime Attestation</Text>
        <Text style={styles.muted}>Collecting attestation…</Text>
      </View>
    );
  }

  const tierAKeys = Object.keys(CAPABILITY_TIER_A);
  const tierBKeys = Object.keys(CAPABILITY_TIER_B);

  return (
    <View style={styles.panel}>
      <Text style={styles.heading}>Runtime Attestation</Text>
      <Text style={styles.meta}>Single source of truth — observational only</Text>

      <Text style={styles.section}>L0 Artifact</Text>
      <LevelRow label="Artifact" value={labelArtifact(attestation.levels.artifact)} />

      <Text style={styles.section}>L1 Runtime</Text>
      <LevelRow label="Runtime" value={labelRuntime(attestation.levels.runtime)} />

      <Text style={styles.section}>L2 Oracle — Aevaran Engine</Text>
      <LevelRow label="Engine" value={labelOracle(attestation.levels.oracle)} />
      {attestation.diagnostics.oracle_probe ? (
        <Text style={styles.detail}>probe: {attestation.diagnostics.oracle_probe}</Text>
      ) : null}
      {attestation.diagnostics.oracle_error ? (
        <Text style={styles.failDetail}>{attestation.diagnostics.oracle_error}</Text>
      ) : null}

      <Text style={styles.section}>L3 Capabilities</Text>
      <CapabilityGroup
        title="C-A — Artifact Oracle"
        keys={tierAKeys}
        capabilities={attestation.capabilities}
        tier="C-A"
      />
      <CapabilityGroup
        title="C-B — Host Oracle"
        keys={tierBKeys}
        capabilities={attestation.capabilities}
        tier="C-B"
      />

      <LevelRow label="Host dependency" value={attestation.host_dependency} />

      {attestation.diagnostics.artifact_source ? (
        <Text style={styles.detail}>artifact source: {attestation.diagnostics.artifact_source}</Text>
      ) : null}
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
  section: {
    color: "#ccc",
    fontSize: 13,
    fontWeight: "700",
    marginTop: 12,
    marginBottom: 4,
  },
  group: { marginTop: 8, marginBottom: 4 },
  groupTitle: { color: "#8af", fontSize: 12, fontWeight: "600", marginBottom: 6 },
  row: { flexDirection: "row", justifyContent: "space-between", marginBottom: 6 },
  label: { color: "#888", fontSize: 12, flex: 1 },
  value: { color: "#ddd", fontSize: 12, fontFamily: "monospace" },
  pass: { color: "#6f6" },
  fail: { color: "#f66" },
  muted: { color: "#888" },
  detail: { color: "#666", fontSize: 11, fontFamily: "monospace", marginTop: 4 },
  failDetail: { color: "#faa", fontSize: 11, fontFamily: "monospace", marginTop: 4 },
});
