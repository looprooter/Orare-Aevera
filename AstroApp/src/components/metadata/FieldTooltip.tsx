import type { ReactNode } from "react";
import { useState } from "react";
import { Platform, Pressable, View } from "react-native";

import { FieldTooltipPanel } from "@/components/metadata/FieldTooltipPanel";
import { resolveAevaraLabel } from "@/lib/presentation/aevaraPresentationContract";
import type { FieldTooltipPayload } from "@/types/fieldMetadata";

type Props = {
  fieldId: string;
  value: unknown;
  tooltip: FieldTooltipPayload | null;
  children: ReactNode;
  /** Same UI label shown for the field (preferred). */
  displayLabel?: string;
};

export function FieldTooltip({ fieldId, value, tooltip, children, displayLabel }: Props) {
  const [open, setOpen] = useState(false);

  if (!tooltip) {
    return <>{children}</>;
  }

  const label = displayLabel ?? resolveAevaraLabel(fieldId);
  const toggle = () => setOpen((v) => !v);

  return (
    <View>
      <Pressable
        onPress={toggle}
        onHoverIn={Platform.OS === "web" ? () => setOpen(true) : undefined}
        onHoverOut={Platform.OS === "web" ? () => setOpen(false) : undefined}
        accessibilityRole="button"
        accessibilityLabel={`${label} field metadata`}
      >
        {children}
      </Pressable>
      {open ? (
        <FieldTooltipPanel
          fieldId={fieldId}
          value={value}
          tooltip={tooltip}
          displayLabel={label}
          variant="developer"
        />
      ) : null}
    </View>
  );
}
