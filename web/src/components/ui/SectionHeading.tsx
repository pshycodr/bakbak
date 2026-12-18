import type { ReactElement } from "react";

import type { SectionHeadingProps } from "@/types";
import { cn } from "@/utils";

export function SectionHeading({
  content,
  tone = "light",
  align = "left",
  className,
}: SectionHeadingProps): ReactElement {
  const isDark = tone === "dark";
  return (
    <div className={cn("max-w-3xl", align === "center" && "mx-auto text-center", className)}>
      <p className={cn("eyebrow", isDark ? "text-mint" : "text-forest")}>{content.eyebrow}</p>
      <h2
        className={cn(
          "display-title mt-3 text-[clamp(2.1rem,4.3vw,3.35rem)]",
          isDark ? "text-cream" : "text-ink",
        )}
      >
        {content.title}
      </h2>
      <p
        className={cn(
          "mt-4 max-w-2xl text-[17px] leading-relaxed",
          align === "center" && "mx-auto",
          isDark ? "text-cream/72" : "text-muted",
        )}
      >
        {content.description}
      </p>
    </div>
  );
}
