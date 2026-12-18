import { X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import type { ReactElement } from "react";
import { useState } from "react";

import { Mascot } from "@/components/mascot/Mascot";
import { GUIDE_TEXT_VARIANTS, WINDOW_TRANSITION } from "@/constants/motion";
import { useActiveGuideStop } from "@/hooks";

export function MascotGuide(): ReactElement {
  const stop = useActiveGuideStop();
  const [isCollapsed, setIsCollapsed] = useState(false);

  if (isCollapsed) {
    return (
      <button
        type="button"
        onClick={() => setIsCollapsed(false)}
        aria-label="Open BakBak guide"
        className="fixed right-5 bottom-5 z-40 hidden items-center gap-2 rounded-full border border-ink/15 bg-cream/95 p-1.5 shadow-card backdrop-blur-md transition-transform hover:-translate-y-0.5 md:inline-flex"
      >
        <Mascot mood={stop.mood} size="sm" alt="" />
      </button>
    );
  }

  return (
    <aside
      aria-label="BakBak guide"
      className="fixed right-5 bottom-5 z-40 hidden max-w-[300px] items-end gap-2.5 md:flex"
    >
      <div className="rounded-[20px] border border-ink/12 bg-cream/95 p-4 shadow-[0_18px_42px_-16px_rgba(6,22,42,0.28)] backdrop-blur-md">
        <div className="flex items-center justify-between gap-3">
          <span className="eyebrow text-[10px] text-forest">{stop.eyebrow}</span>
          <button
            type="button"
            onClick={() => setIsCollapsed(true)}
            aria-label="Minimize guide"
            className="rounded-full p-1 text-muted transition-colors hover:bg-ink/5 hover:text-ink"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
        <AnimatePresence mode="wait" initial={false}>
          <motion.p
            key={stop.sectionId}
            variants={GUIDE_TEXT_VARIANTS}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={WINDOW_TRANSITION}
            className="mt-1.5 text-[13.5px] leading-snug font-medium text-ink"
          >
            {stop.message}
          </motion.p>
        </AnimatePresence>
      </div>
      <div className="shrink-0 rounded-full border border-ink/12 bg-white/95 p-1 shadow-card">
        <Mascot mood={stop.mood} size="sm" alt="" />
      </div>
    </aside>
  );
}
