import { AnimatePresence, motion } from "motion/react";
import type { ReactElement } from "react";

import { SMOOTH_EASE } from "@/constants/motion";

const WORD_SWAP_VARIANTS = {
  initial: { opacity: 0, y: 8, filter: "blur(3px)" },
  animate: { opacity: 1, y: 0, filter: "blur(0px)" },
  exit: { opacity: 0, y: -8, filter: "blur(3px)" },
} as const;

const WORD_SWAP_TRANSITION = {
  duration: 0.24,
  ease: SMOOTH_EASE,
} as const;

export function BentoStatTile({
  wordmark,
  onAdvance,
}: {
  wordmark: string;
  onAdvance: () => void;
}): ReactElement {
  return (
    <article className="ld-bento-tile ld-bento-dark">
      <div className="ld-bento-copy">
        <h3>
          <strong>No word caps or accounts.</strong> Dictate for ten seconds or an hour. Everything
          stays on your device.
        </h3>
      </div>

      <div className="ld-bento-statbox">
        <button
          type="button"
          className="ld-bento-unlimited text-start"
          aria-label={`Unlimited ${wordmark}, click for next script`}
          onClick={onAdvance}
        >
          <span className="ld-bento-unlimited-lead">Unlimited</span>
          <span className="relative block h-[1.22em] overflow-hidden text-[clamp(36px,3.4vw,46px)] leading-[1.12] font-extrabold tracking-[-0.025em]">
            <AnimatePresence mode="popLayout" initial={false}>
              <motion.span
                key={wordmark}
                variants={WORD_SWAP_VARIANTS}
                initial="initial"
                animate="animate"
                exit="exit"
                transition={WORD_SWAP_TRANSITION}
                className="ld-bento-unlimited-word block"
              >
                {wordmark}
              </motion.span>
            </AnimatePresence>
          </span>
        </button>
        <div className="ld-bento-localtag">Offline on your machine</div>
      </div>
    </article>
  );
}
