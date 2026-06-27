import { useCallback, useMemo } from "react";

import { buildFieldTooltip } from "@/lib/fieldMetadata";
import type { FieldMetadata, FieldTooltipPayload } from "@/types/fieldMetadata";

export function useFieldMetadata(registry: Record<string, FieldMetadata> | null) {
  const fields = registry ?? {};

  const getFieldMetadata = useCallback(
    (fieldId: string): FieldMetadata | null => fields[fieldId] ?? null,
    [fields],
  );

  const getRelatedFields = useCallback(
    (fieldId: string): FieldMetadata[] => {
      const meta = fields[fieldId];
      if (!meta?.related_fields?.length) return [];
      return meta.related_fields
        .map((id) => fields[id])
        .filter((entry): entry is FieldMetadata => entry != null);
    },
    [fields],
  );

  const getFieldTooltip = useCallback(
    (fieldId: string): FieldTooltipPayload | null =>
      buildFieldTooltip(fieldId, fields[fieldId]),
    [fields],
  );

  const isReady = useMemo(() => registry !== null, [registry]);

  return {
    isReady,
    getFieldMetadata,
    getRelatedFields,
    getFieldTooltip,
    registry: fields,
  };
}
