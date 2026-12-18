import type { ReactElement } from "react";

import { Keycap } from "@/components/ui/Keycap";
import type { KeycapGroupProps } from "@/types";
import { cn } from "@/utils";

const SHORTCUT_KEYS = [
  { id: "ctrl", label: "Ctrl", isWide: false },
  { id: "alt", label: "Alt", isWide: false },
  { id: "space", label: "Space", isWide: true },
];

export function KeycapGroup({
  isPressed,
  tone = "light",
  size = "md",
  className,
}: KeycapGroupProps): ReactElement {
  return (
    <span
      className={cn("keycap-group", className)}
      role="img"
      aria-label={isPressed ? "Ctrl, Alt and Space are held down" : "Ctrl, Alt and Space"}
    >
      {SHORTCUT_KEYS.map((key) => (
        <Keycap
          key={key.id}
          label={key.label}
          isPressed={isPressed}
          tone={tone}
          size={size}
          isWide={key.isWide}
        />
      ))}
    </span>
  );
}
