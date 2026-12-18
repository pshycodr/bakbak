import type { ReactElement } from "react";

import { Mascot } from "@/components/mascot/Mascot";
import { FloatingPill } from "@/components/pill/FloatingPill";
import { ScriptText } from "@/components/ui/ScriptText";
import { SCRIPT_FONT_CLASS } from "@/constants/scripts";
import type { HoldToTalkCardProps } from "@/types";
import { getMoodForPhase } from "@/utils";

export function HoldToTalkCard({
  sample,
  phase,
  liveText,
  finalText,
}: HoldToTalkCardProps): ReactElement {
  const hasFinalText = finalText.length > 0 && (phase === "done" || phase === "idle");
  const hasWords = finalText.length > 0;
  return (
    <div className="relative pt-16 sm:pt-20">
      <Mascot
        mood={getMoodForPhase(phase)}
        size="lg"
        alt=""
        className="pointer-events-none absolute top-0 right-2 z-20 sm:right-8"
      />

      <div className="relative rounded-[24px] border border-ink/12 bg-white px-6 pt-5 pb-20 shadow-[0_24px_60px_-28px_rgba(6,22,42,0.2)] sm:px-8 sm:pt-6">
        <div className="flex items-center justify-between gap-3 border-b border-ink/8 pb-3.5 text-xs font-semibold text-muted">
          <span>Message to the team</span>
          <span className="font-mono text-[11px] text-muted-light">Active window</span>
        </div>

        <div className="mt-5 min-h-[116px] text-[21px] leading-[1.45] font-semibold tracking-[-0.01em] text-ink sm:min-h-[124px] sm:text-[23px]">
          {hasWords ? (
            <>
              <ScriptText font={sample.font}>{finalText}</ScriptText>
              <span className="text-caret text-caret--green" aria-hidden="true" />
            </>
          ) : (
            <>
              <span className="text-muted-light">
                Hold the button and say something. Your words will appear here.
              </span>
              <span className="text-caret text-caret--green" aria-hidden="true" />
            </>
          )}
        </div>

        <div
          className={`mt-3 inline-flex items-center gap-2 text-xs font-bold text-forest transition-opacity duration-300 ${
            hasFinalText ? "opacity-100" : "opacity-0"
          }`}
          aria-hidden={!hasFinalText}
        >
          <span className="h-1.5 w-1.5 rounded-full bg-forest" aria-hidden="true" />
          {sample.routeLabel}
        </div>

        <div className="pointer-events-none absolute inset-x-0 bottom-0 z-10 flex translate-y-[26px] justify-center">
          <FloatingPill
            state={phase}
            transcript={liveText}
            transcriptFontClass={SCRIPT_FONT_CLASS[sample.font]}
            isVisible={phase !== "idle"}
          />
        </div>
      </div>
    </div>
  );
}
