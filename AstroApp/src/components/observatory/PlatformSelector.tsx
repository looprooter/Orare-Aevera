import { CalendarSelectorBox } from "@/components/CalendarSelectorBox";

export type ObservatoryPlatformId = "developer" | "astronomy" | "astrology";

const PLATFORM_OPTIONS = [
  {
    id: "astrology" as const,
    primary: "Astrology",
    secondary: "Astrology Interface — a slightly more light weight astronomy display",
  },
  {
    id: "astronomy" as const,
    primary: "Astronomy",
    secondary: "Astronomy Interface — a full astronomy display",
  },
  {
    id: "developer" as const,
    primary: "Developer",
    secondary: "Developer Mode — a full developer display",
  },
];

const PLATFORM_LABELS: Record<ObservatoryPlatformId, string> = {
  astrology: "Astrology",
  astronomy: "Astronomy",
  developer: "Developer",
};

type Props = {
  selected: ObservatoryPlatformId;
  onSelect: (id: ObservatoryPlatformId) => void;
};

export function PlatformSelector({ selected, onSelect }: Props) {
  return (
    <CalendarSelectorBox
      label={PLATFORM_LABELS[selected]}
      options={PLATFORM_OPTIONS.map((opt) => ({
        ...opt,
        isCurrent: opt.id === selected,
      }))}
      onSelect={(id) => onSelect(id as ObservatoryPlatformId)}
    />
  );
}
