import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { ReactElement } from "react";

import { BakBakMascot } from "@/components/mascot/BakBakMascot";
import { SECTION_LANGUAGES } from "@/constants/sections";
import { useCycle, useInView, usePrefersReducedMotion } from "@/hooks";

const RING_CYCLE_MS = 2600;
const RING_REVEAL_THRESHOLD = 0.28;
const BUBBLE_STAGGER_MS = 32;
const SETTLE_DURATION_MS = 950;

export function RingSection(): ReactElement {
  const { ref, isInView } = useInView();
  const { ref: revealRef, isInView: isRevealInView } = useInView(RING_REVEAL_THRESHOLD);
  const isReducedMotion = usePrefersReducedMotion();
  const autoIndex = useCycle(SECTION_LANGUAGES.length, RING_CYCLE_MS, isInView);
  const [manualIndex, setManualIndex] = useState<number | null>(null);
  const [hasExpanded, setHasExpanded] = useState<boolean>(isReducedMotion);
  const [isSettled, setIsSettled] = useState<boolean>(isReducedMotion);
  const mascotWrapRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (isReducedMotion || !isRevealInView || hasExpanded) {
      return undefined;
    }
    const frameId = window.requestAnimationFrame(() => {
      setHasExpanded(true);
    });
    const timer = window.setTimeout(() => {
      setIsSettled(true);
    }, SETTLE_DURATION_MS);
    return () => {
      window.cancelAnimationFrame(frameId);
      window.clearTimeout(timer);
    };
  }, [hasExpanded, isReducedMotion, isRevealInView]);

  useLayoutEffect(() => {
    const ringNode = revealRef.current;
    const mascotNode = mascotWrapRef.current;
    if (!ringNode || !mascotNode || isReducedMotion) {
      return undefined;
    }

    const syncBurstOffsets = (): void => {
      const ringRect = ringNode.getBoundingClientRect();
      const mascotRect = mascotNode.getBoundingClientRect();
      const targetX = mascotRect.left - ringRect.left + mascotRect.width / 2;
      const targetY = mascotRect.top - ringRect.top + mascotRect.height / 2;
      const bubbles = ringNode.querySelectorAll<HTMLButtonElement>(".ld-bubble");
      bubbles.forEach((button, index) => {
        const bx = button.offsetLeft + button.offsetWidth / 2;
        const by = button.offsetTop + button.offsetHeight / 2;
        button.style.setProperty("--burst-x", `${Math.round(targetX - bx)}px`);
        button.style.setProperty("--burst-y", `${Math.round(targetY - by)}px`);
        button.style.setProperty("--burst-delay", `${index * BUBBLE_STAGGER_MS}ms`);
      });
    };

    syncBurstOffsets();
    window.addEventListener("resize", syncBurstOffsets, { passive: true });
    return () => {
      window.removeEventListener("resize", syncBurstOffsets);
    };
  }, [isReducedMotion, revealRef]);

  const isExpanded = isReducedMotion || hasExpanded;
  const isBurstSettled = isReducedMotion || isSettled;
  const activeIndex = manualIndex ?? autoIndex;
  const activeLang = SECTION_LANGUAGES[activeIndex] ?? SECTION_LANGUAGES[0];
  if (!activeLang) {
    return <section id="langs" className="ld-sec ld-wrap ld-ringsec" ref={ref} />;
  }

  return (
    <section id="langs" className="ld-sec ld-wrap ld-ringsec" ref={ref}>
      <h2 className="ld-h2">Eleven languages, written natively.</h2>
      <p className="ld-lede">
        Click any bubble or let them orbit: Hindi, Bengali, Tamil, Telugu, Malayalam, Marathi,
        Gujarati, Kannada, Punjabi, Assamese, and English.
      </p>

      <div
        ref={revealRef}
        className={`ld-ring ${isExpanded ? "is-expanded" : ""} ${isBurstSettled ? "is-settled" : ""}`.trim()}
      >
        <div className="ld-mid">
          <div ref={mascotWrapRef} className="inline-flex">
            <BakBakMascot size={190} mood="listening" shouldFollow />
          </div>
          <p key={activeLang.english}>
            {activeLang.native}: {activeLang.sentence}
          </p>
        </div>

        {SECTION_LANGUAGES.map((lang, langIndex) => (
          <button
            key={lang.english}
            type="button"
            className={`ld-bubble ld-b${langIndex}`}
            aria-pressed={langIndex === activeIndex}
            onClick={() => {
              setManualIndex(langIndex);
            }}
          >
            {lang.native}
          </button>
        ))}
      </div>
    </section>
  );
}
