/**
 * Aevara Presentation Contract — Phase 18C
 *
 * Single presentation layer for labels, values, typography, and tooltips.
 * Delegates numeric formatting to observatoryFormat.ts; does not alter engine data.
 */

import { getAstronomyDisplayName } from "@/lib/astronomyDisplayNames";
import { buildFieldTooltip } from "@/lib/fieldMetadata";
import {
  formatObservatoryValue,
  formatObservatoryValueWithUnit,
} from "@/lib/observatoryFormat";
import { resolveObservatoryFieldMetadata } from "@/lib/observatoryTemporalMetadata";
import {
  OBS_ACCENT,
  OBS_LABEL,
  OBS_TYPO,
  OBS_VALUE,
} from "@/lib/observatoryTheme";
import type { FieldMetadata, FieldTooltipPayload } from "@/types/fieldMetadata";

export type AevaraSectionLevel = "panel" | "planet" | "section" | "subsection";

/** Reference typography ladder — matches observatoryTheme.ts OBS_TYPO sizes. */
export const AevaraTypography = {
  panel: "17px",
  planet: "16px",
  section: "15px",
  subsection: "14px",
  variable: "13px",
  value: "13px",
} as const;

const TYPO_BY_LEVEL: Record<AevaraSectionLevel, (typeof OBS_TYPO)[keyof typeof OBS_TYPO]> = {
  panel: OBS_TYPO.panel,
  planet: OBS_TYPO.planet,
  section: OBS_TYPO.section,
  subsection: OBS_TYPO.subSection,
};

export type ResolveAevaraLabelOptions = {
  registry?: Record<string, FieldMetadata>;
  context?: {
    sectionKey?: string;
    groupKey?: string;
    frameKey?: string;
  };
  fallback?: string;
};

/**
 * Resolve a human-readable field label.
 * Priority: registry metadata → astronomyDisplayNames → fallback → field id.
 */
export function resolveAevaraLabel(
  fieldId: string,
  options?: ResolveAevaraLabelOptions,
): string {
  const meta = resolveObservatoryFieldMetadata(fieldId, options?.registry);
  if (meta?.label && meta.label !== fieldId) {
    return meta.label;
  }

  const fromDisplay = getAstronomyDisplayName(fieldId, options?.context);
  const naive = fieldId.replace(/_/g, " ");
  if (fromDisplay !== naive) {
    return fromDisplay;
  }

  if (options?.fallback) return options.fallback;
  if (meta?.label) return meta.label;
  return naive;
}

/**
 * Format a numeric (or scalar) value for display with optional unit symbol.
 * Reuses observatoryFormat — no scientific notation, symbol-only units.
 */
export function formatAevaraValue(
  value: unknown,
  unit?: string | null,
  maxFractionDigits = 6,
): string {
  if (unit !== undefined && unit !== null) {
    return formatObservatoryValueWithUnit(value, unit, maxFractionDigits);
  }
  return formatObservatoryValue(value, maxFractionDigits);
}

/**
 * Section header typography — blue accent hierarchy matching Observatory theme.
 */
export function getAevaraSectionLevelStyle(level: AevaraSectionLevel) {
  const typo = TYPO_BY_LEVEL[level];
  return {
    fontSize: typo.fontSize,
    fontWeight: typo.fontWeight,
    letterSpacing: typo.letterSpacing,
    color: OBS_ACCENT,
  };
}

/** Variable (label) row typography for field rows. */
export function getAevaraVariableStyle() {
  return {
    ...OBS_TYPO.variable,
    color: OBS_LABEL,
  };
}

/** Value column typography for field rows. */
export function getAevaraValueStyle() {
  return {
    ...OBS_TYPO.value,
    color: OBS_VALUE,
    fontFamily: "monospace" as const,
  };
}

/** Nested tree depth-2 header (13px accent) — matches AstronomyPlatform deepSectionHeader. */
export function getAevaraDeepSectionStyle() {
  return {
    fontSize: OBS_TYPO.variable.fontSize,
    fontWeight: "600" as const,
    letterSpacing: OBS_TYPO.subSection.letterSpacing,
    color: OBS_ACCENT,
  };
}

/**
 * Unified tooltip resolution.
 * Priority: registry metadata → observatoryTemporalMetadata fallbacks.
 */
export function resolveAevaraTooltip(
  fieldId: string,
  registry?: Record<string, FieldMetadata>,
): FieldTooltipPayload | null {
  const meta = resolveObservatoryFieldMetadata(fieldId, registry);
  return buildFieldTooltip(fieldId, meta);
}

/** Parse AevaraTypography reference strings to numeric font sizes for StyleSheet. */
export function aevaraFontSize(level: keyof typeof AevaraTypography): number {
  return parseInt(AevaraTypography[level], 10);
}
