import { ArrowUpRight } from "lucide-react";
import type { ReactElement } from "react";

import { BrandMark } from "@/components/layout/BrandMark";
import { SiteNav } from "@/components/layout/SiteNav";
import { ButtonLink } from "@/components/ui/ButtonLink";
import { SITE } from "@/constants/site";
import type { SiteHeaderProps } from "@/types";
import { cn } from "@/utils";

const TONE_CLASS = {
  cream: "sticky top-0 z-50 px-4 pt-3 sm:px-6",
  green: "sticky top-0 z-50 px-4 pt-3 sm:px-6",
  clear: "px-4 pt-3 sm:px-6",
} as const;

export function SiteHeader({
  tone = "cream",
  links,
  brandLabel,
  brandFontClass,
}: SiteHeaderProps): ReactElement {
  const isGreen = tone === "green";
  return (
    <header className={cn(TONE_CLASS[tone])}>
      <div
        className={cn(
          "mx-auto flex h-[52px] max-w-[1120px] items-center justify-between gap-4 rounded-full border p-[5px] backdrop-blur-xl",
          isGreen
            ? "border-ink/10 bg-cream/82 shadow-[0_4px_20px_-8px_rgba(6,22,42,0.14)]"
            : "border-ink/10 bg-cream/90 shadow-[0_4px_20px_-8px_rgba(6,22,42,0.1)]",
        )}
      >
        <div className="flex flex-1 items-center justify-start">
          <a
            href="#top"
            aria-label="BakBak, back to top"
            className="inline-flex h-10 shrink-0 items-center rounded-full pr-2.5 pl-2"
          >
            <BrandMark size="md" label={brandLabel} fontClass={brandFontClass} />
          </a>
        </div>
        <SiteNav links={links} tone="cream" />
        <div className="flex h-10 flex-1 items-center justify-end gap-1.5">
          <a
            href={SITE.githubUrl}
            target="_blank"
            rel="noreferrer"
            className="hidden h-10 items-center gap-1 rounded-full px-3 text-[13.5px] font-semibold text-ink/75 transition-colors hover:bg-ink/6 hover:text-ink sm:inline-flex"
          >
            GitHub
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
          <ButtonLink
            href="#download"
            variant={isGreen ? "ink" : "primary"}
            size="md"
            className="h-10 min-h-0 py-0 shadow-none"
          >
            <span>Download</span>
          </ButtonLink>
        </div>
      </div>
    </header>
  );
}
