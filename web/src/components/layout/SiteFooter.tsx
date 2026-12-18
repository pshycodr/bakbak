import { ArrowUpRight } from "lucide-react";
import type { ReactElement } from "react";

import { BrandMark } from "@/components/layout/BrandMark";
import { NAV_LINKS } from "@/constants/navigation";
import { SITE } from "@/constants/site";
import type { SiteFooterProps } from "@/types";
import { cn } from "@/utils";

const TONE_CLASS = {
  ink: "bg-ink text-cream",
  cream: "border-t border-ink/10 bg-cream text-ink",
  green: "bg-green text-ink",
} as const;

const PROJECT_LINKS = [
  { label: "GitHub repository", href: SITE.githubUrl },
  { label: "Latest release", href: SITE.releasesUrl },
  { label: "Install guide", href: SITE.installGuideUrl },
  { label: "Report an issue", href: SITE.issuesUrl },
  { label: "License", href: SITE.licenseUrl },
];

function getLinkClass(isCream: boolean): string {
  return isCream ? "footer-link text-ink" : "footer-link text-cream";
}

function getEyebrowClass(isDark: boolean): string {
  return isDark ? "eyebrow text-mint" : "eyebrow text-forest";
}

function getMutedClass(isDark: boolean): string {
  return isDark ? "text-cream/55" : "text-ink/60";
}

function renderNavLinks(linkClass: string): ReactElement {
  return (
    <ul className="mt-5 space-y-3 text-sm">
      {NAV_LINKS.map((link) => (
        <li key={link.href}>
          <a className={linkClass} href={link.href}>
            {link.label}
          </a>
        </li>
      ))}
    </ul>
  );
}

function renderProjectLinks(linkClass: string): ReactElement {
  return (
    <ul className="mt-5 space-y-3 text-sm">
      {PROJECT_LINKS.map((link) => (
        <li key={link.href}>
          <a
            className={cn(linkClass, "inline-flex items-center gap-1")}
            href={link.href}
            target="_blank"
            rel="noreferrer"
          >
            {link.label}
            <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
          </a>
        </li>
      ))}
    </ul>
  );
}

export function SiteFooter({ tone = "ink", variationId }: SiteFooterProps): ReactElement {
  const isDark = tone === "ink";
  const isCream = tone === "cream";
  const linkClass = getLinkClass(isCream);
  const mutedClass = getMutedClass(isDark);
  const chipClass = isDark ? "border-cream/15 text-cream/75" : "border-ink/15 text-ink/75";

  return (
    <footer
      className={cn("site-footer", TONE_CLASS[tone])}
      data-tone={tone}
      data-variation={variationId}
    >
      <div className="container-page grid gap-12 py-16 lg:grid-cols-[1.5fr_1fr_1fr]">
        <div className="max-w-sm">
          <BrandMark tone={isDark ? "cream" : "ink"} size="lg" />
          <p
            className={cn(
              "mt-4 text-[15px] leading-relaxed",
              isDark ? "text-cream/65" : "text-ink/70",
            )}
          >
            Offline push-to-talk voice dictation for Linux. Hold a shortcut, speak, release, and
            your words land where the cursor is.
          </p>
          <div className="mt-5 flex flex-wrap gap-2 text-xs font-semibold">
            <span className={cn("rounded-full border px-3 py-1", chipClass)}>
              Version {SITE.version}
            </span>
            <span className={cn("rounded-full border px-3 py-1", chipClass)}>{SITE.license}</span>
          </div>
        </div>

        <div>
          <h3 className={getEyebrowClass(isDark)}>On this page</h3>
          {renderNavLinks(linkClass)}
        </div>

        <div>
          <h3 className={getEyebrowClass(isDark)}>Project</h3>
          {renderProjectLinks(linkClass)}
        </div>
      </div>

      <div className={cn("border-t", isDark ? "border-cream/10" : "border-ink/10")}>
        <div className="container-page flex flex-col gap-3 py-6 text-xs leading-relaxed sm:flex-row sm:items-center sm:justify-between">
          <p className={mutedClass}>
            BakBak {SITE.version}. Source code is {SITE.license}. The BakBak name and logo are not
            licensed for reuse.
          </p>
          <p className={mutedClass}>Offline push-to-talk voice dictation for Linux.</p>
        </div>
      </div>
    </footer>
  );
}
