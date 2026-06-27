/** Phase 17G — extended field metadata from COSMOLOGY registry v2. */

export type FieldMetadata = {
  id: string;
  label: string;
  description: string;
  unit: string | null;
  canonical_source: string | null;
  family: string;
  category: string;
  layer: "direct" | "derived" | "view_model";
  is_human_scale: boolean;
  is_canonical: boolean;
  visible_in: string[];
  short_description?: string | null;
  examples?: string[] | null;
  related_fields?: string[] | null;
  display_priority?: number | null;
  interpretation?: string | null;
};

export type FieldMetadataRegistryResponse = {
  registry: string;
  count: number;
  fields: Record<string, FieldMetadata>;
};

export type FieldTooltipPayload = {
  fieldId: string;
  label: string;
  description: string;
  shortDescription: string | null;
  interpretation: string | null;
  unit: string | null;
  canonicalSource: string | null;
  examples: string[];
  relatedFields: string[];
  family: string;
  category: string;
  layer: string;
  isHumanScale: boolean;
  isCanonical: boolean;
  visibleIn: string[];
  displayPriority: number | null;
};
