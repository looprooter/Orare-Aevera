import { StyleSheet, Text, View } from "react-native";

import { FieldTooltip } from "@/components/metadata/FieldTooltip";
import { MetadataCollapsible } from "@/components/metadata/MetadataCollapsible";
import { getAstronomyGroupDisplayName } from "@/lib/astronomyDisplayNames";
import {
  formatObservatoryValue,
  formatObservatoryValueWithUnit,
} from "@/lib/observatoryFormat";
import { OBS_ACCENT, OBS_LABEL, OBS_TYPO, OBS_VALUE } from "@/lib/observatoryTheme";
import {
  resolveAevaraLabel,
  resolveAevaraTooltip,
} from "@/lib/presentation/aevaraPresentationContract";
import type { FieldMetadata } from "@/types/fieldMetadata";

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

function groupLabelStyle(depth: number) {
  if (depth === 0) return styles.sectionLabel;
  if (depth === 1) return styles.subSectionLabel;
  return styles.deepSectionLabel;
}

function formatScalar(value: unknown, fieldId: string, fieldMetadata?: Record<string, FieldMetadata>) {
  const unit = fieldMetadata?.[fieldId]?.unit ?? null;
  if (typeof value === "number" || typeof value === "boolean") {
    return formatObservatoryValueWithUnit(value, unit);
  }
  return formatObservatoryValue(value);
}

function resolveGroupLabel(key: string, depth: number): string {
  if (depth <= 1) {
    return getAstronomyGroupDisplayName(key);
  }
  return getAstronomyGroupDisplayName(key, "earth_orientation");
}

type TreeProps = {
  data: unknown;
  label?: string;
  depth?: number;
  fieldMetadata?: Record<string, FieldMetadata>;
};

export function ObservatoryDataTree({
  data,
  label,
  depth = 0,
  fieldMetadata,
}: TreeProps) {
  if (data === null || data === undefined) {
    return (
      <View style={[styles.row, { paddingLeft: depth * 8 }]}>
        {label ? <Text style={styles.key}>{label}:</Text> : null}
        <Text style={styles.scalar}>—</Text>
      </View>
    );
  }

  if (Array.isArray(data)) {
    return (
      <View style={{ paddingLeft: depth * 8 }}>
        {label ? <Text style={groupLabelStyle(depth)}>{label} [{data.length}]</Text> : null}
        {data.map((item, i) => (
          <ObservatoryDataTree
            key={i}
            data={item}
            label={`[${i}]`}
            depth={depth + 1}
            fieldMetadata={fieldMetadata}
          />
        ))}
      </View>
    );
  }

  if (isPlainObject(data)) {
    const entries = Object.entries(data);
    return (
      <View style={{ paddingLeft: depth * 8 }}>
        {label ? <Text style={groupLabelStyle(depth)}>{resolveGroupLabel(label, depth)}</Text> : null}
        {entries.map(([k, v]) =>
          isPlainObject(v) || Array.isArray(v) ? (
            <ObservatoryDataTree
              key={k}
              data={v}
              label={k}
              depth={depth + 1}
              fieldMetadata={fieldMetadata}
            />
          ) : (
            <View key={k}>
              <FieldTooltip
                fieldId={k}
                value={v}
                tooltip={resolveAevaraTooltip(k, fieldMetadata)}
                displayLabel={resolveAevaraLabel(k, { registry: fieldMetadata })}
              >
                <View style={styles.row}>
                  <Text style={styles.key}>{k}:</Text>
                  <Text style={styles.scalar}>{formatScalar(v, k, fieldMetadata)}</Text>
                </View>
              </FieldTooltip>
              {fieldMetadata?.[k] ? (
                <MetadataCollapsible
                  fieldId={k}
                  metadata={fieldMetadata[k]}
                  fieldMetadata={fieldMetadata}
                  depth={depth + 1}
                />
              ) : null}
            </View>
          ),
        )}
      </View>
    );
  }

  return (
    <View style={[styles.row, { paddingLeft: depth * 8 }]}>
      {label ? <Text style={styles.key}>{label}:</Text> : null}
      <Text style={styles.scalar}>{formatObservatoryValue(data)}</Text>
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
  key: {
    color: OBS_LABEL,
    ...OBS_TYPO.variable,
    flex: 1,
  },
  scalar: {
    color: OBS_VALUE,
    ...OBS_TYPO.value,
    fontFamily: "monospace",
    textAlign: "right",
    flex: 1,
  },
  sectionLabel: {
    color: OBS_ACCENT,
    ...OBS_TYPO.section,
    marginTop: 10,
    marginBottom: 6,
  },
  subSectionLabel: {
    color: OBS_ACCENT,
    ...OBS_TYPO.subSection,
    marginTop: 8,
    marginBottom: 4,
  },
  deepSectionLabel: {
    color: OBS_ACCENT,
    fontSize: 13,
    fontWeight: "600",
    marginTop: 6,
    marginBottom: 2,
  },
});
