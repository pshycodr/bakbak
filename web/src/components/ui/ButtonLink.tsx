import { ArrowUpRight } from "lucide-react";
import type { ReactElement } from "react";

import type { ButtonLinkProps, ButtonSize, ButtonVariant } from "@/types";
import { cn } from "@/utils";

const VARIANT_CLASS: Record<ButtonVariant, string> = {
  primary:
    "border border-forest/20 bg-green text-ink shadow-sm hover:bg-seafoam hover:-translate-y-px active:translate-y-0",
  ink: "border border-ink bg-ink text-cream shadow-sm hover:bg-ink-soft hover:-translate-y-px active:translate-y-0",
  light: "border border-line bg-white text-ink shadow-sm hover:border-ink/25 hover:bg-cream",
  outline: "border border-ink/20 bg-transparent text-ink hover:border-ink/45 hover:bg-ink/5",
  quiet: "border border-transparent bg-transparent text-ink hover:bg-ink/5",
};

const SIZE_CLASS: Record<ButtonSize, string> = {
  md: "min-h-10 px-5 py-2 text-sm",
  lg: "min-h-13 px-6 py-3 text-[15px]",
};

export function ButtonLink({
  href,
  children,
  variant = "primary",
  size = "md",
  className,
  isExternal = false,
  icon,
}: ButtonLinkProps): ReactElement {
  const isFilled = variant === "primary" || variant === "ink";
  return (
    <a
      href={href}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-full font-bold tracking-[-0.01em] whitespace-nowrap transition-[transform,background-color,border-color,color] duration-150 select-none",
        VARIANT_CLASS[variant],
        SIZE_CLASS[size],
        className,
      )}
      {...(isExternal ? { target: "_blank", rel: "noreferrer" } : {})}
    >
      <span>{children}</span>
      {icon}
      {isExternal && !icon && isFilled ? (
        <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
      ) : null}
    </a>
  );
}
