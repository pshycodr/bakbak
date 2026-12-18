import { Info, Mic } from "lucide-react";
import type { KeyboardEvent, PointerEvent, ReactElement } from "react";
import { useState } from "react";

import { HoldToTalkCard } from "@/components/interactive/parts/HoldToTalkCard";
import { KeycapGroup } from "@/components/ui/KeycapGroup";
import { ScriptText } from "@/components/ui/ScriptText";
import { DEMO_SAMPLES, DEMO_SCRIPT_IDS } from "@/constants/scripts";
import { useHoldToTalk } from "@/hooks";
import type { DemoScriptId, HoldToTalkDemoProps, PillState } from "@/types";
import { cn } from "@/utils";

function getHoldLabel(phase: PillState, isHolding: boolean): string {
  if (isHolding) {
    return "Listening. Let go to finish.";
  }
  if (phase === "cleaning" || phase === "transcribing" || phase === "formatting") {
    return "Working on it...";
  }
  if (phase === "done") {
    return "Typing it in...";
  }
  if (phase === "no-speech") {
    return "Hold while you speak";
  }
  return "Hold to talk";
}

function getChipClass(isSelected: boolean): string {
  if (isSelected) {
    return "border-ink bg-ink text-cream";
  }
  return "border-ink/12 bg-white/75 text-ink hover:border-ink/30 hover:bg-white";
}

function getHoldButtonClass(isHolding: boolean, isDisabled: boolean): string {
  const base = isHolding
    ? "border-ink bg-ink text-cream shadow-sm"
    : "border-forest/25 bg-green text-ink shadow-sm hover:bg-seafoam";
  return cn(base, isDisabled && "cursor-default opacity-80");
}

export function HoldToTalkDemo({ className }: HoldToTalkDemoProps): ReactElement {
  const [selectedId, setSelectedId] = useState<DemoScriptId>("english");
  const sample = DEMO_SAMPLES[selectedId];
  const { phase, liveText, finalText, isHolding, startHold, endHold } = useHoldToTalk(sample);
  const isBusy = phase === "cleaning" || phase === "transcribing" || phase === "formatting";

  const handlePointerDown = (event: PointerEvent<HTMLButtonElement>): void => {
    if (event.button !== 0) {
      return;
    }
    event.currentTarget.setPointerCapture(event.pointerId);
    startHold();
  };

  const handlePointerUp = (event: PointerEvent<HTMLButtonElement>): void => {
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    endHold();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>): void => {
    if ((event.key === " " || event.key === "Enter") && !event.repeat) {
      event.preventDefault();
      startHold();
    }
  };

  const handleKeyUp = (event: KeyboardEvent<HTMLButtonElement>): void => {
    if (event.key === " " || event.key === "Enter") {
      event.preventDefault();
      endHold();
    }
  };

  return (
    <div className={cn("relative", className)}>
      <HoldToTalkCard sample={sample} phase={phase} liveText={liveText} finalText={finalText} />

      <div
        className="mt-11 flex flex-wrap gap-2"
        role="group"
        aria-label="Choose a simulated dictation sample"
      >
        {DEMO_SCRIPT_IDS.map((id) => {
          const item = DEMO_SAMPLES[id];
          const labelFont = item.id === "mixed" ? "latin" : item.font;
          return (
            <button
              key={id}
              type="button"
              aria-pressed={id === selectedId}
              disabled={isHolding || isBusy}
              onClick={() => setSelectedId(id)}
              className={cn(
                "inline-flex items-center gap-2 rounded-full border px-3.5 py-2 text-[13px] font-bold transition-all duration-150 disabled:cursor-default",
                getChipClass(id === selectedId),
              )}
            >
              <ScriptText font={labelFont}>{item.label}</ScriptText>
            </button>
          );
        })}
      </div>

      <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-stretch">
        <div className="flex items-center justify-center rounded-2xl bg-white/55 px-3 py-2.5 ring-1 ring-ink/5 sm:justify-start">
          <KeycapGroup isPressed={isHolding} size="sm" tone="light" />
        </div>
        <button
          type="button"
          aria-pressed={isHolding}
          disabled={isBusy}
          onPointerDown={handlePointerDown}
          onPointerUp={handlePointerUp}
          onPointerCancel={endHold}
          onLostPointerCapture={endHold}
          onKeyDown={handleKeyDown}
          onKeyUp={handleKeyUp}
          onBlur={endHold}
          onContextMenu={(event) => event.preventDefault()}
          className={cn(
            "flex min-h-[50px] flex-1 touch-none items-center justify-center gap-2.5 rounded-2xl border px-5 py-3 text-[15px] font-bold transition-all duration-100 select-none focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ink",
            getHoldButtonClass(isHolding, isBusy),
          )}
        >
          {isHolding ? (
            <span className="relative flex h-2.5 w-2.5" aria-hidden="true">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-mint opacity-70" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-mint" />
            </span>
          ) : (
            <Mic className="h-[18px] w-[18px]" aria-hidden="true" />
          )}
          <span>{getHoldLabel(phase, isHolding)}</span>
        </button>
      </div>

      <p className="mt-4 flex items-start gap-2 text-[13px] leading-relaxed text-muted">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-forest" aria-hidden="true" />
        <span>
          A simulation, not live transcription. No microphone is used. Hold the button with a mouse,
          or focus it and hold Space. Release to see the cleanup, transcription and paste steps.
        </span>
      </p>
    </div>
  );
}
