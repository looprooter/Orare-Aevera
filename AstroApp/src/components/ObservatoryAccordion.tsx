import type { ReactNode } from "react";

import { ExpandablePanel } from "@/components/PanelBox";

type Props = {
  title: string;
  defaultOpen?: boolean;
  children: ReactNode;
};

/** Observatory section accordion — icon-free bordered panel (UI-FIX-1). */
export function ObservatoryAccordion({ title, defaultOpen = false, children }: Props) {
  return (
    <ExpandablePanel title={title} defaultExpanded={defaultOpen} variant="blue-accent">
      {children}
    </ExpandablePanel>
  );
}
