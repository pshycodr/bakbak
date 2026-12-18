import type { ReactElement } from "react";

import type { BrandMarkProps } from "@/types";
import { cn } from "@/utils";

const IMAGE_SIZE = {
  sm: "h-6 w-6",
  md: "h-7 w-7",
  lg: "h-10 w-10",
} as const;

const TEXT_SIZE = {
  sm: "text-lg",
  md: "text-[21px]",
  lg: "text-[26px]",
} as const;

export function BrandMark({
  tone = "ink",
  size = "md",
  label = "BakBak",
  fontClass,
  className,
}: BrandMarkProps): ReactElement {
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <img
        src="/brand/mascot.png"
        alt=""
        className={cn(
          "block shrink-0 object-contain drop-shadow-[0_0_0.6px_rgba(6,22,42,0.55)]",
          IMAGE_SIZE[size],
        )}
        draggable={false}
      />
      <span
        className={cn(
          "font-display inline-block translate-y-[1px] leading-[1.15] font-extrabold tracking-[-0.035em]",
          TEXT_SIZE[size],
          fontClass,
          tone === "ink" ? "text-ink" : "text-cream",
        )}
      >
        {label}
      </span>
    </span>
  );
}
