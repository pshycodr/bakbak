import type { ReactElement } from "react";

import type { KeycapProps } from "@/types";
import { cn } from "@/utils";

export function Keycap({
  label,
  isPressed,
  tone,
  size,
  isWide = false,
}: KeycapProps): ReactElement {
  return (
    <kbd
      className={cn("keycap", `keycap--${tone}`, `keycap--${size}`, isWide && "keycap--wide")}
      data-pressed={isPressed}
    >
      {label}
    </kbd>
  );
}
