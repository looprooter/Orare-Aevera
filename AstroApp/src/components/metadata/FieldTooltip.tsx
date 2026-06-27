import type { ReactNode } from "react";
import { useState } from "react";
import { Platform, Pressable, View } from "react-native";

import { FieldTooltipPanel } from "@/components/metadata/FieldTooltipPanel";
import type { FieldTooltipPayload } from "@/types/fieldMetadata";

type Props = {
  fieldId: string;
  value: unknown;
  tooltip: FieldTooltipPayload | null;
  children: ReactNode;
};

export function FieldTooltip({ fieldId, value, tooltip, children }: Props) {
  const [open, setOpen] = useState(false);

  if (!tooltip) {
    return <>{children}</>;
  }

  const toggle = () => setOpen((v) => !v);

  return (
    <View>
      <Pressable
        onPress={toggle}
        onHoverIn={Platform.OS === "web" ? () => setOpen(true) : undefined}
        onHoverOut={Platform.OS === "web" ? () => setOpen(false) : undefined}
        accessibilityRole="button"
        accessibilityLabel={`${fieldId} field metadata`}
      >
        {children}
      </Pressable>
      {open ? (
        <FieldTooltipPanel fieldId={fieldId} value={value} tooltip={tooltip} variant="developer" />
      ) : null}
    </View>
  );
}
