import { Info, RotateCw } from "lucide-react";
import type { ReactElement } from "react";
import { useEffect, useState } from "react";

import { ContextWindow } from "@/components/interactive/parts/ContextWindow";
import { FloatingPill } from "@/components/pill/FloatingPill";
import { CONTEXT_APPS, getContextApp, getNextContextAppId } from "@/constants/contexts";
import { DEMO_SAMPLES, SCRIPT_FONT_CLASS } from "@/constants/scripts";
import { TIMINGS } from "@/constants/timings";
import { useAutoDictation } from "@/hooks";
import type { AnyWindowDemoProps, ContextAppId } from "@/types";
import { cn, getTotalDuration } from "@/utils";

export function AnyWindowDemo({ className }: AnyWindowDemoProps): ReactElement {
  const [selectedId, setSelectedId] = useState<ContextAppId>("chat");
  const [runKey, setRunKey] = useState(0);
  const [isAuto, setIsAuto] = useState(true);
  const app = getContextApp(selectedId);
  const sample = DEMO_SAMPLES[app.sampleId];
  const { phase, liveText, finalText } = useAutoDictation(sample, runKey);
  const hasFinal = finalText.length > 0;

  const total = getTotalDuration(sample) + TIMINGS.autoAdvancePauseMs;

  useEffect(() => {
    if (!isAuto) {
      return () => undefined;
    }
    const scheduledForRun = runKey;
    const timeoutId = window.setTimeout(() => {
      if (scheduledForRun !== runKey) {
        return;
      }
      setSelectedId(getNextContextAppId(selectedId));
      setRunKey((value) => value + 1);
    }, total);
    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [isAuto, runKey, selectedId, total]);

  const handleSelect = (id: ContextAppId): void => {
    setSelectedId(id);
    setIsAuto(false);
    setRunKey((value) => value + 1);
  };

  const handleReplay = (): void => {
    setRunKey((value) => value + 1);
  };

  const transcriptVisible = phase === "listening" && liveText.length > 0;

  return (
    <div className={cn("relative", className)}>
      <div
        className="flex flex-wrap items-center justify-center gap-2"
        role="tablist"
        aria-label="Choose a window"
      >
        {CONTEXT_APPS.map((item) => {
          const isSelected = item.id === selectedId;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              onClick={() => handleSelect(item.id)}
              className={cn(
                "inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-semibold transition-all duration-150",
                isSelected
                  ? "border-ink bg-ink text-cream"
                  : "border-ink/12 bg-white/80 text-ink hover:border-ink/30 hover:bg-white",
              )}
            >
              <item.icon className="h-4 w-4" aria-hidden="true" />
              {item.label}
            </button>
          );
        })}
      </div>

      <div className="relative mt-6 pt-2">
        <div className="relative rounded-[26px] border border-ink/10 bg-sand/75 p-2.5 shadow-[0_24px_60px_-30px_rgba(6,22,42,0.18)] sm:p-4">
          <div className="rounded-[18px] px-2 pt-4 pb-20 sm:px-4 sm:pb-24">
            <ContextWindow app={app} phase={phase} liveText={liveText} finalText={finalText} />
          </div>
          <div className="pointer-events-none absolute inset-x-0 bottom-0 z-10 flex translate-y-[42%] justify-center px-3">
            <FloatingPill
              state={phase}
              transcript={transcriptVisible ? liveText : ""}
              transcriptFontClass={SCRIPT_FONT_CLASS[sample.font]}
              isVisible={phase !== "idle" || hasFinal}
            />
          </div>
        </div>
      </div>

      <div className="mt-14 flex flex-col items-center gap-4">
        <div className="flex flex-wrap items-center justify-center gap-2 text-center">
          <span className="inline-flex items-center gap-2 rounded-full bg-ink/5 px-3 py-1.5 text-xs font-bold text-ink">
            <span className="h-1.5 w-1.5 rounded-full bg-forest" aria-hidden="true" />
            {sample.englishName}
          </span>
          <span className="rounded-full bg-pale-mint px-3 py-1.5 text-xs font-bold text-ink">
            {sample.routeLabel}
          </span>
          <span className="text-xs font-semibold text-muted">
            {isAuto ? "Auto-playing, pick a tab to take over" : "Manual mode"}
          </span>
        </div>
        <p className="max-w-xl text-center text-sm leading-relaxed text-muted">{app.hint}</p>
        <button
          type="button"
          onClick={handleReplay}
          className="inline-flex items-center gap-2 rounded-full border border-ink/15 bg-white px-4 py-2 text-sm font-bold text-ink transition-colors hover:border-ink/40 hover:bg-cream"
        >
          <RotateCw className="h-4 w-4" aria-hidden="true" />
          Replay simulation
        </button>
        <p className="flex items-center gap-1.5 text-xs leading-relaxed text-muted">
          <Info className="h-3.5 w-3.5 shrink-0 text-forest" aria-hidden="true" />
          Simulated demo. No microphone is used and no text leaves this page.
        </p>
      </div>
    </div>
  );
}
