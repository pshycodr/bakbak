import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import { FloatingPill } from "@/components/pill/FloatingPill";
import { BENTO_DONE_MS, BENTO_LISTEN_MS, BENTO_WINDOW_SAMPLES } from "@/constants/bento";
import { SMOOTH_EASE } from "@/constants/motion";
import { usePrefersReducedMotion } from "@/hooks";

const TEXT_SWAP_VARIANTS = {
  initial: { opacity: 0, y: 4, filter: "blur(2px)" },
  animate: { opacity: 1, y: 0, filter: "blur(0px)" },
  exit: { opacity: 0, y: -4, filter: "blur(2px)" },
} as const;

const TEXT_SWAP_TRANSITION = {
  duration: 0.2,
  ease: SMOOTH_EASE,
} as const;

export function BentoWindowTile({ isInView }: { isInView: boolean }): ReactElement {
  const isReducedMotion = usePrefersReducedMotion();
  const [sampleIndex, setSampleIndex] = useState<number>(0);
  const [isDone, setIsDone] = useState<boolean>(isReducedMotion);

  useEffect(() => {
    if (!isInView || isReducedMotion) {
      return undefined;
    }

    const delayMs = isDone ? BENTO_DONE_MS : BENTO_LISTEN_MS;
    const timer = window.setTimeout(() => {
      if (isDone) {
        setIsDone(false);
        setSampleIndex((prev) => (prev + 1) % BENTO_WINDOW_SAMPLES.length);
      } else {
        setIsDone(true);
      }
    }, delayMs);

    return () => {
      window.clearTimeout(timer);
    };
  }, [isInView, isReducedMotion, isDone]);

  const sample = BENTO_WINDOW_SAMPLES[sampleIndex] ?? BENTO_WINDOW_SAMPLES[0];
  if (!sample) {
    return <article className="ld-bento-tile ld-bento-hero" />;
  }

  const showDone = isReducedMotion || isDone;

  return (
    <article className="ld-bento-tile ld-bento-hero">
      <div className="ld-bento-copy">
        <h3>
          <strong>Type straight into any window.</strong> Release the shortcut and your words paste
          right at the cursor.
        </h3>
      </div>

      <div className="ld-bento-stage-crop">
        <div className="ld-bento-win">
          <div className="ld-bento-winbar">
            <div className="ld-window-dots" aria-hidden="true">
              <span />
              <span />
              <span />
            </div>
            <span className="ld-bento-appname">{sample.appLabel}</span>
            <div className="ld-bento-wintabs" role="tablist" aria-label="Window examples">
              {BENTO_WINDOW_SAMPLES.map((item, itemPos) => (
                <button
                  key={item.id}
                  type="button"
                  role="tab"
                  aria-selected={itemPos === sampleIndex}
                  onClick={() => {
                    setSampleIndex(itemPos);
                    setIsDone(false);
                  }}
                >
                  {item.langBadge}
                </button>
              ))}
            </div>
          </div>

          <div className="ld-bento-winbody">
            <div className="ld-bento-bars" aria-hidden="true">
              <span className="w-[62%]" />
              <span className="w-[46%]" />
            </div>

            <div className={`ld-bento-field ${showDone ? "done" : ""}`}>
              <AnimatePresence mode="popLayout" initial={false}>
                {!showDone ? (
                  <motion.span
                    key={`listening-${sample.id}`}
                    variants={TEXT_SWAP_VARIANTS}
                    initial="initial"
                    animate="animate"
                    exit="exit"
                    transition={TEXT_SWAP_TRANSITION}
                    className="ld-bento-listening block"
                  >
                    Listening at cursor...
                    <i />
                  </motion.span>
                ) : (
                  <motion.p
                    key={`pasted-${sample.id}`}
                    variants={TEXT_SWAP_VARIANTS}
                    initial="initial"
                    animate="animate"
                    exit="exit"
                    transition={TEXT_SWAP_TRANSITION}
                  >
                    {sample.dictated}
                  </motion.p>
                )}
              </AnimatePresence>
            </div>

            <div className="ld-bento-pillwrap">
              <FloatingPill state={showDone ? "done" : "listening"} size="sm" />
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}
