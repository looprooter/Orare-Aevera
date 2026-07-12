import { useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";

import { FieldInfoIcon } from "@/components/metadata/FieldInfoIcon";
import { AstronomyFieldRow } from "@/components/observatory/AstronomyFieldRow";
import { useAstNowOptional } from "@/context/AstNowProvider";
import { fetchAstCalendarAt } from "@/lib/calendarApi";
import {
  formatAstDisplay,
  formatUtcIsoForAstronomy,
  parseAstOracleCalendar,
  type AstOracleCalendar,
} from "@/lib/observatoryAstTime";
import { OBSERVATORY_TEMPORAL_FIELD_IDS } from "@/lib/observatoryTemporalMetadata";
import {
  getAevaraValueStyle,
  getAevaraVariableStyle,
  resolveAevaraLabel,
  resolveAevaraTooltip,
} from "@/lib/presentation/aevaraPresentationContract";
import type { FieldMetadata } from "@/types/fieldMetadata";

type Props = {
  data: Record<string, unknown>;
  fieldMetadata?: Record<string, FieldMetadata>;
};

const SECONDARY_FIELD_ORDER = ["julian_date", "tt_seconds_since_j2000"] as const;

function TemporalRow({
  fieldId,
  value,
  rawValue,
  fieldMetadata,
}: {
  fieldId: string;
  value: string;
  rawValue: unknown;
  fieldMetadata?: Record<string, FieldMetadata>;
}) {
  const label = resolveAevaraLabel(fieldId, { registry: fieldMetadata });
  const tooltip = resolveAevaraTooltip(fieldId, fieldMetadata);

  return (
    <View style={styles.row}>
      <View style={styles.labelWrap}>
        <Text style={styles.label}>{label}:</Text>
        <FieldInfoIcon
          fieldId={fieldId}
          value={rawValue}
          tooltip={tooltip}
          displayLabel={label}
        />
      </View>
      <Text style={styles.value}>{value}</Text>
    </View>
  );
}

/**
 * Mayan Atomic / AST presentation.
 *
 * Time: cosmology live `ast_mayan_atomic_s` (full precision).
 * Date: shared AstNowProvider (same calendar.ast authority as Calendar),
 * with cosmology/bundle fallbacks when shared state is not yet ready.
 */
export function MayanAtomicPanel({ data, fieldMetadata }: Props) {
  const sharedAst = useAstNowOptional()?.astNow ?? null;
  const mayanAtomicS =
    typeof data.ast_mayan_atomic_s === "number" ? data.ast_mayan_atomic_s : null;
  const utcIso = typeof data.utc_iso === "string" ? data.utc_iso : null;
  const bundledCalendar = parseAstOracleCalendar(data.ast_oracle_calendar);
  const [fallbackCalendar, setFallbackCalendar] = useState<AstOracleCalendar | null>(
    bundledCalendar,
  );

  useEffect(() => {
    if (sharedAst != null) return;
    if (bundledCalendar != null) {
      setFallbackCalendar(bundledCalendar);
      return;
    }
    if (mayanAtomicS == null) {
      setFallbackCalendar(null);
      return;
    }

    let cancelled = false;
    fetchAstCalendarAt(mayanAtomicS)
      .then((ast) => {
        if (cancelled) return;
        setFallbackCalendar({ day: ast.day, month: ast.month, year: ast.year });
      })
      .catch(() => {
        if (!cancelled) setFallbackCalendar(null);
      });

    return () => {
      cancelled = true;
    };
  }, [
    sharedAst,
    mayanAtomicS,
    bundledCalendar?.day,
    bundledCalendar?.month,
    bundledCalendar?.year,
  ]);

  const astCalendar: AstOracleCalendar | null =
    sharedAst != null
      ? { day: sharedAst.day, month: sharedAst.month, year: sharedAst.year }
      : fallbackCalendar;

  const astDisplay =
    mayanAtomicS != null ? formatAstDisplay(astCalendar, mayanAtomicS) : null;
  const utcDisplay = formatUtcIsoForAstronomy(utcIso) ?? "—";
  const astFieldId = OBSERVATORY_TEMPORAL_FIELD_IDS.astOracleTime;
  const astLabel = resolveAevaraLabel(astFieldId, {
    registry: fieldMetadata,
    fallback: "AST",
  });

  return (
    <View>
      <AstronomyFieldRow
        fieldId="ast_mayan_atomic_s"
        value={data.ast_mayan_atomic_s}
        sectionKey="mayan_atomic"
        fieldMetadata={fieldMetadata}
        useFriendlyLabels
      />

      <View style={styles.row}>
        <View style={styles.labelWrap}>
          <Text style={styles.label}>{astLabel}:</Text>
          <FieldInfoIcon
            fieldId={astFieldId}
            value={astDisplay}
            tooltip={resolveAevaraTooltip(astFieldId, fieldMetadata)}
            displayLabel={astLabel}
          />
        </View>
        <Text style={styles.value}>{astDisplay ?? "—"}</Text>
      </View>

      <TemporalRow
        fieldId={OBSERVATORY_TEMPORAL_FIELD_IDS.utcIso}
        value={utcDisplay}
        rawValue={utcIso}
        fieldMetadata={fieldMetadata}
      />

      {SECONDARY_FIELD_ORDER.map((fieldId) =>
        data[fieldId] !== undefined ? (
          <AstronomyFieldRow
            key={fieldId}
            fieldId={fieldId}
            value={data[fieldId]}
            sectionKey="mayan_atomic"
            fieldMetadata={fieldMetadata}
            registryFieldId={fieldId}
            useFriendlyLabels
          />
        ) : null,
      )}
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
    ...getAevaraValueStyle(),
    textAlign: "right",
    flex: 1,
  },
});
