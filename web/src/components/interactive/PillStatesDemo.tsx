import { Volume2 } from "lucide-react";
import type { ReactElement } from "react";
import { useState } from "react";

import { FloatingPill } from "@/components/pill/FloatingPill";
import { KeycapGroup } from "@/components/ui/KeycapGroup";
import { PILL_STATE_OPTIONS } from "@/constants/landing";
import type { PillState, PillStatesDemoProps } from "@/types";
import { cn } from "@/utils";

function getPreviewLine(selectedState: PillState): string {
  if (selectedState === "cleaning") {
    return "Reducing keyboard clicks and room hum before turning speech into text.";
  }
  if (selectedState === "transcribing") {
    return "Listening in English and converting your speech locally on your computer.";
  }
  if (selectedState === "formatting") {
    return "Spoken: “so move the design review to tomorrow at ten”. Adding punctuation and casing.";
  }
  if (selectedState === "no-speech") {
    return "Held for too short a moment. Nothing was pasted and the pill fades away.";
  }
  return "";
}

function renderPreviewBody(selectedState: PillState): ReactElement {
  if (selectedState === "listening") {
    return (
      <p className="text-sm leading-relaxed font-semibold">
        so move the design review to tomorrow at ten
        <span className="pill-caret" aria-hidden="true" />
      </p>
    );
  }
  if (selectedState === "done") {
    return (
      <p className="text-sm leading-relaxed font-semibold">
        Move the design review to tomorrow at ten.
      </p>
    );
  }
  return <p className="text-sm leading-relaxed text-muted">{getPreviewLine(selectedState)}</p>;
}

function getStateButtonClass(isSelected: boolean): string {
  if (isSelected) {
    return "border-mint bg-mint text-ink";
  }
  return "border-cream/15 bg-cream/5 text-cream/75 hover:border-cream/35 hover:bg-cream/10 hover:text-cream";
}

export function PillStatesDemo({ className }: PillStatesDemoProps): ReactElement {
  const [selectedState, setSelectedState] = useState<PillState>("listening");
  const option =
    PILL_STATE_OPTIONS.find((item) => item.id === selectedState) ?? PILL_STATE_OPTIONS[0];

  return (
    <div className={cn("grid gap-6 lg:grid-cols-[1fr_1.05fr] lg:items-stretch", className)}>
      <div className="flex flex-wrap content-start gap-2" role="group" aria-label="Pill states">
        {PILL_STATE_OPTIONS.map((item) => (
          <button
            key={item.id}
            type="button"
            aria-pressed={item.id === selectedState}
            onClick={() => setSelectedState(item.id)}
            className={cn(
              "rounded-full border px-4 py-2 text-sm font-bold transition-all duration-150",
              getStateButtonClass(item.id === selectedState),
            )}
          >
            {item.label}
          </button>
        ))}
        <div className="mt-5 w-full rounded-2xl border border-cream/10 bg-cream/5 p-5">
          <div className="flex items-center gap-2 text-xs font-bold tracking-[0.12em] text-mint uppercase">
            <Volume2 className="h-4 w-4" aria-hidden="true" />
            {option?.label ?? "Pill state"}
          </div>
          <p className="mt-3 text-[15px] leading-relaxed text-cream/75">{option?.description}</p>
        </div>
      </div>

      <div className="relative flex min-h-[300px] flex-col justify-between overflow-hidden rounded-[28px] border border-cream/10 bg-ink-soft p-5 sm:p-7">
        <div
          className="bg-dot-grid-light pointer-events-none absolute inset-0 opacity-70"
          aria-hidden="true"
        />
        <div className="relative flex items-center justify-between gap-3">
          <span className="text-xs font-bold tracking-[0.12em] text-cream/45 uppercase">
            Overlay preview
          </span>
          <KeycapGroup isPressed={selectedState === "listening"} tone="dark" size="sm" />
        </div>

        <div className="relative flex min-h-[170px] flex-col items-center justify-center gap-4 py-6">
          <div className="pointer-events-none w-full max-w-[330px] rounded-2xl border border-cream/10 bg-cream p-4 text-ink shadow-[0_20px_40px_-24px_rgba(0,0,0,0.6)]">
            {renderPreviewBody(selectedState)}
          </div>
          <FloatingPill state={selectedState} isVisible />
        </div>

        <p className="relative text-center text-xs leading-relaxed text-cream/45">
          The real overlay is 232 px wide and sits 64 px from the bottom by default. This preview is
          larger than life.
        </p>
      </div>
    </div>
  );
}
