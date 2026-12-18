import type { ReactElement } from "react";

import type { BadgeProps } from "@/types";
import { cn } from "@/utils";

const TONE_CLASS = {
  mint: "border-forest/15 bg-pale-mint text-ink",
  ink: "border-ink bg-ink text-cream",
  outline: "border-ink/15 bg-transparent text-ink",
  cream: "border-ink/10 bg-cream text-ink",
  sand: "border-ink/10 bg-sand text-ink",
} as const;

export function Badge({ children, tone = "mint", className }: BadgeProps): ReactElement {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs leading-none font-semibold whitespace-nowrap",
        TONE_CLASS[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}
