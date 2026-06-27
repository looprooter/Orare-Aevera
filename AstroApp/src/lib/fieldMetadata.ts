import type { FieldMetadata, FieldTooltipPayload } from "@/types/fieldMetadata";

/** Build a tooltip payload from registry metadata (presentation only). */
export function buildFieldTooltip(
  fieldId: string,
  metadata: FieldMetadata | null | undefined,
): FieldTooltipPayload | null {
  if (!metadata) return null;
  return {
    fieldId,
    label: metadata.label,
    description: metadata.description,
    shortDescription: metadata.short_description ?? null,
    interpretation: metadata.interpretation ?? null,
    unit: metadata.unit,
    canonicalSource: metadata.canonical_source,
    examples: metadata.examples ?? [],
    relatedFields: metadata.related_fields ?? [],
    family: metadata.family,
    category: metadata.category,
    layer: metadata.layer,
    isHumanScale: metadata.is_human_scale,
    isCanonical: metadata.is_canonical,
    visibleIn: metadata.visible_in,
    displayPriority: metadata.display_priority ?? null,
  };
}

/** JSON-safe metadata node for collapsible tree display. */
export function metadataForDisplay(meta: FieldMetadata): Record<string, unknown> {
  const out: Record<string, unknown> = {
    description: meta.description,
    unit: meta.unit,
    canonical_source: meta.canonical_source,
    family: meta.family,
    category: meta.category,
    layer: meta.layer,
    is_human_scale: meta.is_human_scale,
    is_canonical: meta.is_canonical,
    visible_in: meta.visible_in,
  };
  if (meta.short_description) out.short_description = meta.short_description;
  if (meta.interpretation) out.interpretation = meta.interpretation;
  if (meta.examples?.length) out.examples = meta.examples;
  if (meta.related_fields?.length) out.related_fields = meta.related_fields;
  if (meta.display_priority != null) out.display_priority = meta.display_priority;
  return out;
}
