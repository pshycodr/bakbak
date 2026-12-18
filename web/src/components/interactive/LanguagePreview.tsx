import { AnimatePresence, motion } from "motion/react";
import type { ReactElement } from "react";
import { useEffect, useState } from "react";

import { ContextWindow } from "@/components/interactive/parts/ContextWindow";
import { FloatingPill } from "@/components/pill/FloatingPill";
import { ScriptText } from "@/components/ui/ScriptText";
import { CONTEXT_APPS, getContextApp, getNextContextAppId } from "@/constants/contexts";
import { PILL_SPRING, WINDOW_TRANSITION, WINDOW_VARIANTS } from "@/constants/motion";
import { DEMO_SAMPLES, LANGUAGE_SCRIPT_IDS, SCRIPT_FONT_CLASS } from "@/constants/scripts";
import { TIMINGS } from "@/constants/timings";
import { useAutoDictation } from "@/hooks";
import type { ContextAppId, DemoScriptId, LanguagePreviewProps } from "@/types";
import { cn, getTotalDuration } from "@/utils";

function renderAppTabs(appId: ContextAppId, onSelectApp: (id: ContextAppId) => void): ReactElement {
  return (
    <div className="flex flex-wrap justify-center gap-1.5">
      {CONTEXT_APPS.map((item) => {
        const isSelected = item.id === appId;
        return (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={isSelected}
            onClick={() => onSelectApp(item.id)}
            className={cn(
              "relative inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors duration-150",
              isSelected
                ? "border-ink text-cream"
                : "border-ink/12 bg-cream/70 text-ink hover:border-ink/30 hover:bg-cream",
            )}
          >
            {isSelected ? (
              <motion.span
                layoutId="preview-app-pill"
                transition={PILL_SPRING}
                className="absolute inset-0 rounded-full bg-ink"
                aria-hidden="true"
              />
            ) : null}
            <item.icon className="relative z-10 h-3.5 w-3.5" aria-hidden="true" />
            <span className="relative z-10">{item.label}</span>
          </button>
        );
      })}
    </div>
  );
}

function renderLanguageChips(
  selectedId: DemoScriptId,
  onSelect: (id: DemoScriptId) => void,
): ReactElement {
  return (
    <div
      className="flex flex-wrap justify-center gap-1.5"
      role="group"
      aria-label="Pick a language sample"
    >
      {LANGUAGE_SCRIPT_IDS.map((id) => {
        const item = DEMO_SAMPLES[id];
        const isSelected = id === selectedId;
        const chipFont = item.id === "mixed" ? "latin" : item.font;
        return (
          <button
            key={id}
            type="button"
            aria-pressed={isSelected}
            onClick={() => onSelect(id)}
            className={cn(
              "relative rounded-full border px-3 py-1.5 text-[12.5px] leading-none font-bold transition-colors duration-150",
              isSelected
                ? "border-ink text-cream"
                : "border-ink/12 bg-cream/70 text-ink hover:border-ink/35 hover:bg-cream",
            )}
          >
            {isSelected ? (
              <motion.span
                layoutId="preview-lang-pill"
                transition={PILL_SPRING}
                className="absolute inset-0 rounded-full bg-ink"
                aria-hidden="true"
              />
            ) : null}
            <ScriptText font={chipFont} className="relative z-10">
              {item.id === "mixed" ? "Mixed" : item.label}
            </ScriptText>
          </button>
        );
      })}
    </div>
  );
}

function getNextLanguageId(currentId: DemoScriptId): DemoScriptId {
  const currentIndex = LANGUAGE_SCRIPT_IDS.indexOf(currentId);
  const nextIndex = (currentIndex + 1) % LANGUAGE_SCRIPT_IDS.length;
  return LANGUAGE_SCRIPT_IDS[nextIndex] ?? "english";
}

export function LanguagePreview({
  selectedId,
  runKey,
  onSelect,
  className,
}: LanguagePreviewProps): ReactElement {
  const [appId, setAppId] = useState<ContextAppId>("chat");
  const [localRun, setLocalRun] = useState(0);
  const sample = DEMO_SAMPLES[selectedId];
  const app = getContextApp(appId);
  const combinedRun = runKey + localRun;
  const { phase, liveText, finalText } = useAutoDictation(sample, combinedRun);
  const totalDuration = getTotalDuration(sample) + TIMINGS.autoAdvancePauseMs;

  useEffect(() => {
    const scheduledRun = combinedRun;
    const timeoutId = window.setTimeout(() => {
      if (scheduledRun !== combinedRun) {
        return;
      }
      setAppId((current) => getNextContextAppId(current));
      onSelect(getNextLanguageId(selectedId));
      setLocalRun((value) => value + 1);
    }, totalDuration);
    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [combinedRun, onSelect, selectedId, totalDuration]);

  const handleSelectApp = (nextAppId: ContextAppId): void => {
    setAppId(nextAppId);
    setLocalRun((value) => value + 1);
  };

  const transcriptVisible = phase === "listening" && liveText.length > 0;

  return (
    <div className={cn("relative", className)}>
      <div className="rounded-[26px] border border-ink/12 bg-white p-3.5 shadow-[0_24px_60px_-28px_rgba(6,22,42,0.22)] sm:p-5">
        <div className="pb-3.5" role="tablist" aria-label="Choose an application window">
          {renderAppTabs(appId, handleSelectApp)}
        </div>

        <div className="relative h-[340px] overflow-hidden rounded-[20px] border border-ink/10 bg-white sm:h-[360px]">
          <AnimatePresence initial={false}>
            <motion.div
              key={`${appId}:${selectedId}`}
              variants={WINDOW_VARIANTS}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={WINDOW_TRANSITION}
              className="absolute inset-0"
            >
              <ContextWindow
                app={app}
                phase={phase}
                liveText={liveText}
                finalText={finalText}
                sampleId={selectedId}
                font={sample.font}
              />
            </motion.div>
          </AnimatePresence>
          <div className="pointer-events-none absolute inset-x-0 bottom-3 z-10 flex justify-center px-3">
            <FloatingPill
              state={phase}
              transcript={transcriptVisible ? liveText : ""}
              transcriptFontClass={SCRIPT_FONT_CLASS[sample.font]}
              size="sm"
              isVisible={phase !== "idle"}
            />
          </div>
        </div>

        <div className="mt-5 border-t border-ink/8 pt-3.5">
          {renderLanguageChips(selectedId, onSelect)}
        </div>
      </div>
    </div>
  );
}
