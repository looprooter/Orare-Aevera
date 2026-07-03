import { StyleSheet, Text, View } from "react-native";

import { useArtifactPolicy } from "@/hooks/useArtifactPolicy";
import type { ArtifactIssue } from "@/engine/policy/artifactPolicy";
import { aevaraFontSize } from "@/lib/presentation/aevaraPresentationContract";

function IssueBlock({ issue }: { issue: ArtifactIssue }) {
  const icon = issue.severity === "ERROR" ? "✖" : issue.severity === "WARN" ? "⚠" : "ℹ";
  return (
    <View style={styles.issue}>
      <Text style={[styles.issueTitle, issue.severity === "ERROR" && styles.errorText]}>
        {icon} [{issue.module}] {issue.message}
      </Text>
      {issue.expected !== undefined ? (
        <Text style={styles.issueDetail}>expected: {issue.expected}</Text>
      ) : null}
      {issue.actual !== undefined ? (
        <Text style={styles.issueDetail}>actual: {issue.actual}</Text>
      ) : null}
    </View>
  );
}

export function ArtifactPolicyPanel() {
  const policy = useArtifactPolicy();
  const warnings = policy.issues.filter((i) => i.severity === "WARN");
  const errors = policy.issues.filter((i) => i.severity === "ERROR");
  const infos = policy.issues.filter((i) => i.severity === "INFO");

  return (
    <View style={styles.panel}>
      <Text style={styles.heading}>Artifact Policy ({policy.mode})</Text>
      <Text style={styles.meta}>
        Last checked:{" "}
        {policy.lastChecked ? new Date(policy.lastChecked).toISOString() : "not yet"}
      </Text>

      {policy.issues.length === 0 ? (
        <Text style={styles.ok}>No artifact issues recorded.</Text>
      ) : (
        <>
          {errors.length > 0 ? (
            <>
              <Text style={styles.sectionTitle}>✖ Artifact Errors</Text>
              {errors.map((issue) => (
                <IssueBlock key={issue.id} issue={issue} />
              ))}
            </>
          ) : null}

          {warnings.length > 0 ? (
            <>
              <Text style={styles.sectionTitle}>⚠ Artifact Warnings (Aevara Runtime)</Text>
              {warnings.map((issue) => (
                <IssueBlock key={issue.id} issue={issue} />
              ))}
            </>
          ) : null}

          {infos.length > 0 ? (
            <>
              <Text style={styles.sectionTitle}>ℹ Artifact Info</Text>
              {infos.map((issue) => (
                <IssueBlock key={issue.id} issue={issue} />
              ))}
            </>
          ) : null}
        </>
      )}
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
  ok: { color: "#6f6", fontSize: 13 },
  sectionTitle: { color: "#fa0", fontWeight: "600", marginTop: 8, marginBottom: 6 },
  issue: { marginBottom: 10 },
  issueTitle: { color: "#faa", fontSize: 13, fontWeight: "600" },
  errorText: { color: "#f66" },
  issueDetail: {
    color: "#aaa",
    fontSize: 11,
    fontFamily: "monospace",
    marginTop: 2,
    marginLeft: 8,
  },
});
