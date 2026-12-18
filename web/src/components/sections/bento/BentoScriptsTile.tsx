import { AnimatePresence, motion } from "motion/react";
import type { ReactElement } from "react";

import { BENTO_SCRIPT_ITEMS } from "@/constants/bento";
import { SMOOTH_EASE } from "@/constants/motion";

const CHIP_PILL_SPRING = {
  type: "spring",
  duration: 0.36,
  bounce: 0,
} as const;

const SCRIPT_WORD_VARIANTS = {
  initial: { opacity: 0, y: 6, filter: "blur(2px)" },
  animate: { opacity: 1, y: 0, filter: "blur(0px)" },
  exit: { opacity: 0, y: -6, filter: "blur(2px)" },
} as const;

const SCRIPT_WORD_TRANSITION = {
  duration: 0.22,
  ease: SMOOTH_EASE,
} as const;

export function BentoScriptsTile({
  scriptIndex,
  onSelectScript,
}: {
  scriptIndex: number;
  onSelectScript: (index: number) => void;
}): ReactElement {
  const activeScript = BENTO_SCRIPT_ITEMS[scriptIndex] ?? BENTO_SCRIPT_ITEMS[0];
  if (!activeScript) {
    return <article className="ld-bento-tile ld-bento-tint" />;
  }

  return (
    <article className="ld-bento-tile ld-bento-tint">
      <div className="ld-bento-copy">
        <h3>
          <strong>Eleven languages, one flow.</strong> Mix English with Hindi, Bengali, or regional
          scripts without switching modes.
        </h3>
      </div>

      <div className="ld-bento-scripts">
        <div className="ld-bento-wordmark relative h-[1.22em] overflow-hidden">
          <AnimatePresence mode="popLayout" initial={false}>
            <motion.span
              key={activeScript.wordmark}
              variants={SCRIPT_WORD_VARIANTS}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={SCRIPT_WORD_TRANSITION}
              className="block"
            >
              {activeScript.wordmark}
            </motion.span>
          </AnimatePresence>
        </div>

        <div className="ld-bento-script-strip" role="group" aria-label="Sample scripts">
          {BENTO_SCRIPT_ITEMS.map((item, itemPosition) => {
            const isSelected = itemPosition === scriptIndex;
            return (
              <button
                key={item.native}
                type="button"
                aria-pressed={isSelected}
                onClick={() => {
                  onSelectScript(itemPosition);
                }}
              >
                {isSelected ? (
                  <motion.span
                    layoutId="bento-script-pill"
                    transition={CHIP_PILL_SPRING}
                    className="ld-bento-script-bg"
                    aria-hidden="true"
                  />
                ) : null}
                <span className="relative z-10">{item.native}</span>
              </button>
            );
          })}
        </div>
      </div>
    </article>
  );
}
