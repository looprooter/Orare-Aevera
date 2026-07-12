import { StyleSheet, Text, View } from "react-native";

import { FieldInfoIcon } from "@/components/metadata/FieldInfoIcon";
import {
  getAstronomyNestedUnit,
  resolveAstronomyRegistryFieldId,
} from "@/lib/astronomyDisplayNames";
import { moonPhaseName, zodiacSignOnly } from "@/lib/labels";
import {
  formatAevaraValue,
  getAevaraValueStyle,
  getAevaraVariableStyle,
  resolveAevaraLabel,
  resolveAevaraTooltip,
} from "@/lib/presentation/aevaraPresentationContract";
import type { FieldMetadata, FieldTooltipPayload } from "@/types/fieldMetadata";

function formatDisplayValue(fieldId: string, value: unknown, unit?: string | null): string {
  const base = formatAevaraValue(value, unit);
  if (typeof value !== "number") return base;

  if (fieldId === "ecliptic_longitude_deg") {
    return `${base} · ${zodiacSignOnly(value)}`;
  }
  if (
    fieldId === "phase_angle_deg" ||
    fieldId === "ascending_node_deg" ||
    fieldId === "descending_node_deg" ||
    fieldId === "current_ayanamsha_deg" ||
    fieldId.startsWith("ayanamsha_")
  ) {
    const suffix =
      fieldId === "phase_angle_deg" ? moonPhaseName(value) : zodiacSignOnly(value);
    return `${base} · ${suffix}`;
  }
  return base;
}

type Props = {
  fieldId: string;
  value: unknown;
  unit?: string | null;
  groupKey?: string;
  sectionKey?: string;
  displayLabel?: string;
  fieldMetadata?: Record<string, FieldMetadata>;
  registryFieldId?: string;
  tooltipOverride?: FieldTooltipPayload | null;
  useFriendlyLabels?: boolean;
};

export function AstronomyFieldRow({
  fieldId,
  value,
  unit,
  groupKey,
  sectionKey,
  displayLabel,
  fieldMetadata,
  registryFieldId,
  tooltipOverride,
  useFriendlyLabels = false,
}: Props) {
  const registryId = registryFieldId ?? resolveAstronomyRegistryFieldId(groupKey, fieldId);
  const tooltip = tooltipOverride ?? resolveAevaraTooltip(registryId, fieldMetadata);
  const uiLabel = resolveAevaraLabel(fieldId, {
    registry: fieldMetadata,
    context: { sectionKey, groupKey },
  });
  const label = displayLabel ?? (useFriendlyLabels ? uiLabel : registryId);
  const nestedUnit = getAstronomyNestedUnit(groupKey, fieldId);
  const displayUnit = unit ?? nestedUnit ?? fieldMetadata?.[registryId]?.unit ?? null;
  const displayValue = formatDisplayValue(registryId, value, displayUnit);

  return (
    <View style={styles.row}>
      <View style={styles.labelWrap}>
        <Text style={styles.label}>{label}:</Text>
        <FieldInfoIcon
          fieldId={registryId}
          value={value}
          tooltip={tooltip}
          displayLabel={displayLabel ?? uiLabel}
        />
      </View>
      <Text style={styles.value}>{displayValue}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    paddingVertical: 4,
    gap: 12,
  },
  labelWrap: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    flexWrap: "wrap",
  },
  label: {
    ...getAevaraVariableStyle(),
    flexShrink: 1,
  },
  value: {
    flex: 1,
    ...getAevaraValueStyle(),
    textAlign: "right",
  },
});
