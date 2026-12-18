import { AnimatePresence, motion } from "motion/react";
import type { ReactElement } from "react";

import { LanguagePreview } from "@/components/interactive/LanguagePreview";
import { ButtonLink } from "@/components/ui/ButtonLink";
import { WORDMARK_TRANSITION, WORDMARK_VARIANTS } from "@/constants/motion";
import { DEMO_SAMPLES, SCRIPT_FONT_CLASS } from "@/constants/scripts";
import type { HeroSectionProps } from "@/types";

export function HeroSection({
  selectedId,
  runKey,
  onSelect,
  onReplay,
}: HeroSectionProps): ReactElement {
  const sample = DEMO_SAMPLES[selectedId];
  const wordmark = sample.id === "mixed" ? "बकबक" : sample.wordmark;

  return (
    <section className="container-page pt-10 pb-14 sm:pt-14 sm:pb-20">
      <div className="mx-auto max-w-4xl text-center">
        <div className="relative h-[4.8rem] overflow-hidden sm:h-[5.75rem]">
          <AnimatePresence initial={false}>
            <motion.div
              key={sample.id}
              variants={WORDMARK_VARIANTS}
              initial="initial"
              animate="animate"
              exit="exit"
              transition={WORDMARK_TRANSITION}
              className={`${SCRIPT_FONT_CLASS[sample.font]} absolute inset-0 flex items-center justify-center text-[clamp(3.2rem,6.4vw,4.9rem)] leading-none font-extrabold tracking-[-0.04em] whitespace-nowrap text-ink`}
            >
              {wordmark}
            </motion.div>
          </AnimatePresence>
        </div>
        <h1 className="editorial-title mt-4 text-[clamp(2.8rem,5.5vw,4.7rem)] text-ink">
          Type the way <em className="italic">you actually talk.</em>
        </h1>
        <p className="mx-auto mt-5 max-w-[60ch] text-[1.125rem] leading-[1.6] text-pretty text-ink/80">
          Hold a key, speak English, Hindi, Bengali, or mix eleven languages mid-sentence. BakBak
          writes clean text into any app, completely offline.
        </p>
        <div className="mt-7 flex flex-wrap justify-center gap-3">
          <ButtonLink href="#download" variant="ink" size="lg">
            Download BakBak
          </ButtonLink>
          <ButtonLink href="#langs" variant="outline" size="lg" className="border-ink/30">
            See languages
          </ButtonLink>
        </div>
      </div>

      <LanguagePreview
        selectedId={selectedId}
        runKey={runKey}
        onSelect={onSelect}
        onReplay={onReplay}
        className="mx-auto mt-9 max-w-4xl sm:mt-11"
      />
    </section>
  );
}
