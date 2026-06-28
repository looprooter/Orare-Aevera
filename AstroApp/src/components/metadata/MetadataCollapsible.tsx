import { ExpandablePanel } from "@/components/PanelBox";
import { ObservatoryDataTree } from "@/components/ObservatoryDataTree";
import { metadataForDisplay } from "@/lib/fieldMetadata";
import type { FieldMetadata } from "@/types/fieldMetadata";

type Props = {
  fieldId: string;
  metadata: FieldMetadata;
  fieldMetadata?: Record<string, FieldMetadata>;
  depth: number;
};

export function MetadataCollapsible({ fieldId, metadata, fieldMetadata, depth }: Props) {
  return (
    <ExpandablePanel
      title="metadata"
      subtitle={fieldId}
      titleAlign="left"
      variant="blue-accent"
      style={{ paddingLeft: depth * 10, marginTop: 4, marginBottom: 0 }}
    >
      <ObservatoryDataTree
        data={metadataForDisplay(metadata)}
        depth={depth + 1}
        fieldMetadata={fieldMetadata}
      />
    </ExpandablePanel>
  );
}
