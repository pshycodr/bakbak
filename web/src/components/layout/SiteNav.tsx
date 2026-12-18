import type { ReactElement } from "react";

import type { SiteNavProps } from "@/types";
import { cn } from "@/utils";

export function SiteNav({ links, tone }: SiteNavProps): ReactElement {
  return (
    <nav aria-label="Page sections" className="hidden items-center gap-1 lg:flex">
      {links.map((link) => (
        <a
          key={link.href}
          href={link.href}
          className={cn(
            "rounded-full px-3 py-1.5 text-[13.5px] font-semibold transition-colors",
            tone === "cream"
              ? "text-ink/72 hover:bg-ink/6 hover:text-ink"
              : "text-ink/80 hover:bg-ink/10 hover:text-ink",
          )}
        >
          {link.label}
        </a>
      ))}
    </nav>
  );
}
