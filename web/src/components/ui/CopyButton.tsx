import { Check, Copy } from "lucide-react";
import type { ReactElement } from "react";

import { useCopy } from "@/hooks";
import type { CopyButtonProps } from "@/types";
import { cn } from "@/utils";

export function CopyButton({
  text,
  label = "Copy",
  tone = "light",
}: CopyButtonProps): ReactElement {
  const { isCopied, copy } = useCopy();
  return (
    <button
      type="button"
      onClick={() => copy(text)}
      className={cn(
        "inline-flex shrink-0 items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-bold transition-colors",
        tone === "light"
          ? "bg-ink/6 text-ink hover:bg-ink/12"
          : "bg-cream/10 text-cream hover:bg-cream/20",
      )}
      aria-label={isCopied ? "Copied to clipboard" : `${label} command`}
    >
      {isCopied ? (
        <Check className="h-3.5 w-3.5" strokeWidth={2.6} aria-hidden="true" />
      ) : (
        <Copy className="h-3.5 w-3.5" aria-hidden="true" />
      )}
      <span aria-live="polite">{isCopied ? "Copied" : label}</span>
    </button>
  );
}
