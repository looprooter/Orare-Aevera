import { StyleSheet, Text, View } from "react-native";

import { resolveAevaraLabel } from "@/lib/presentation/aevaraPresentationContract";
import { formatObservatoryValue } from "@/lib/observatoryFormat";
import type { FieldTooltipPayload } from "@/types/fieldMetadata";

function fmtValue(value: unknown): string {
  return formatObservatoryValue(value);
}

type PanelProps = {
  fieldId: string;
  value: unknown;
  tooltip: FieldTooltipPayload;
  variant?: "developer" | "astronomy";
  /** Existing UI row label — preferred over resolving from fieldId alone. */
  displayLabel?: string;
};

export function FieldTooltipPanel({
  fieldId,
  value,
  tooltip,
  variant = "developer",
  displayLabel,
}: PanelProps) {
  const unitSuffix = tooltip.unit ? ` ${tooltip.unit}` : "";
  const summary = `${fmtValue(value)}${unitSuffix}`;
  const title = displayLabel ?? resolveAevaraLabel(fieldId);
  const relatedLabels = tooltip.relatedFields.map((id) => resolveAevaraLabel(id));

  return (
    <View style={styles.panel}>
      <Text style={styles.title}>
        {title}
        {"\n"}
        {summary}
      </Text>
      <View style={styles.rule} />
      <Text style={styles.body}>{tooltip.shortDescription ?? tooltip.description}</Text>
      {variant === "developer" && tooltip.canonicalSource ? (
        <Text style={styles.metaLine}>Derived from: {tooltip.canonicalSource}</Text>
      ) : null}
      {tooltip.interpretation ? (
        <>
          <Text style={styles.section}>Interpretation:</Text>
          <Text style={styles.body}>{tooltip.interpretation}</Text>
        </>
      ) : null}
      {tooltip.examples.length > 0 ? (
        <>
          <Text style={styles.section}>Examples:</Text>
          {tooltip.examples.map((ex) => (
            <Text key={ex} style={styles.bullet}>
              • {ex}
            </Text>
          ))}
        </>
      ) : null}
      {relatedLabels.length > 0 ? (
        <>
          <Text style={styles.section}>Related:</Text>
          <Text style={styles.related}>{relatedLabels.join("\n")}</Text>
        </>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  panel: {
    marginLeft: 8,
    marginBottom: 6,
    padding: 8,
    borderLeftWidth: 2,
    borderLeftColor: "#234",
    backgroundColor: "#0a1018",
  },
  title: {
    color: "#9cf",
    fontSize: 11,
    fontFamily: "monospace",
    marginBottom: 4,
  },
  rule: {
    height: StyleSheet.hairlineWidth,
    backgroundColor: "#234",
    marginVertical: 4,
  },
  body: {
    color: "#aaa",
    fontSize: 10,
    lineHeight: 14,
    fontFamily: "monospace",
  },
  metaLine: {
    color: "#778",
    fontSize: 10,
    marginTop: 4,
    fontFamily: "monospace",
  },
  section: {
    color: "#6af",
    fontSize: 10,
    marginTop: 6,
    fontFamily: "monospace",
  },
  bullet: {
    color: "#999",
    fontSize: 10,
    marginLeft: 4,
    fontFamily: "monospace",
  },
  related: {
    color: "#888",
    fontSize: 10,
    fontFamily: "monospace",
  },
});
