import type { ReactElement } from "react";
import { useEffect, useState } from "react";

import { BakBakMascot } from "@/components/mascot/BakBakMascot";
import { usePrefersReducedMotion } from "@/hooks";
import { cn } from "@/utils";

const INTRO_SMILE_MS = 500;
const INTRO_EXIT_MS = 1150;
const INTRO_DONE_MS = 1450;

export function MascotIntro(): ReactElement | null {
  const isReduced = usePrefersReducedMotion();
  const [stage, setStage] = useState<"wake" | "smile" | "exit" | "done">(
    isReduced ? "done" : "wake",
  );

  useEffect(() => {
    if (isReduced) {
      return () => undefined;
    }
    const smileTimer = window.setTimeout(() => setStage("smile"), INTRO_SMILE_MS);
    const exitTimer = window.setTimeout(() => setStage("exit"), INTRO_EXIT_MS);
    const doneTimer = window.setTimeout(() => setStage("done"), INTRO_DONE_MS);
    return () => {
      window.clearTimeout(smileTimer);
      window.clearTimeout(exitTimer);
      window.clearTimeout(doneTimer);
    };
  }, [isReduced]);

  if (stage === "done") {
    return null;
  }

  return (
    <div
      className={cn(
        "fixed inset-0 z-[100] flex flex-col items-center justify-center bg-cream transition-[opacity,transform] duration-300 ease-[cubic-bezier(0.23,1,0.32,1)]",
        stage === "exit" && "pointer-events-none -translate-y-4 opacity-0",
      )}
      role="dialog"
      aria-label="BakBak welcome"
    >
      <div className="flex flex-col items-center text-center">
        <BakBakMascot mood={stage === "wake" ? "listening" : "done"} size={170} />
        <p className="editorial-title mt-4 text-3xl text-ink sm:text-4xl">
          Speak <em className="italic">freely.</em>
        </p>
        <p className="mt-2 text-sm font-medium text-muted">Offline voice dictation</p>
        <button
          type="button"
          onClick={() => setStage("done")}
          className="mt-6 rounded-full border border-ink/15 bg-white px-4 py-1.5 text-xs font-semibold text-muted transition-colors hover:border-ink/35 hover:text-ink"
        >
          Skip intro
        </button>
      </div>
    </div>
  );
}
