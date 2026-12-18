import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import { BakBakMascot } from "@/components/mascot/BakBakMascot";
import { FloatingPill } from "@/components/pill/FloatingPill";
import {
  HOW_BUBBLE_DELAYS_MS,
  HOW_CYCLE_MS,
  HOW_MASCOT_SIZE,
  HOW_PHASE_DURATIONS_MS,
  HOW_PILL_STATES,
} from "@/constants/howMotion";
import { MIXED_BUBBLES, SECTION_LANGUAGES } from "@/constants/sections";
import { useCycle, useInView, usePrefersReducedMotion } from "@/hooks";

export function HowSection(): ReactElement {
  const { ref, isInView } = useInView();
  const isReducedMotion = usePrefersReducedMotion();
  const [phase, setPhase] = useState<number>(0);
  const langIndex = useCycle(SECTION_LANGUAGES.length, HOW_CYCLE_MS, isInView);

  useEffect(() => {
    if (!isInView || isReducedMotion) {
      return undefined;
    }
    const durationMs = HOW_PHASE_DURATIONS_MS[phase] ?? HOW_CYCLE_MS;
    const timer = window.setTimeout(() => {
      setPhase((prev) => (prev + 1) % HOW_PILL_STATES.length);
    }, durationMs);
    return () => {
      window.clearTimeout(timer);
    };
  }, [isInView, isReducedMotion, phase]);

  const isHolding = phase === 1;
  const pillState = HOW_PILL_STATES[phase] ?? "listening";
  const landedLang = SECTION_LANGUAGES[langIndex] ?? SECTION_LANGUAGES[0];
  const landedText = landedLang ? landedLang.sentence : "";

  return (
    <section id="how" className="ld-sec ld-wrap" ref={ref}>
      <h2 className="ld-h2">Hold. Speak. Done.</h2>
      <p className="ld-lede">
        There is no window to open and no button to find. You stay exactly where you were.
      </p>
      <div className="ld-how">
        <div className="ld-how-row">
          <div className="ld-how-t">
            <span className="n">1</span>
            <h3>Hold the keys</h3>
            <p>
              Press Ctrl+Alt+Space anywhere and start talking. A small pill appears so you know it
              is listening.
            </p>
          </div>
          <div className="ld-vis keyvis">
            <div className={`ld-hk2 ${isHolding ? "down" : ""}`}>
              <kbd>ctrl</kbd>
              <kbd>alt</kbd>
              <kbd>space</kbd>
            </div>
            <FloatingPill state={pillState} size="sm" />
          </div>
        </div>

        <div className="ld-how-row flip">
          <div className="ld-how-t">
            <span className="n">2</span>
            <h3>Speak in your own mix</h3>
            <p>
              Switch between English and your language mid-sentence. Say it the way it comes out of
              your mouth.
            </p>
          </div>
          <div className="ld-vis ld-mixvis">
            {MIXED_BUBBLES.map((bubble, bubbleIndex) => (
              <div
                key={bubble.label}
                className="ld-bub"
                style={{ animationDelay: HOW_BUBBLE_DELAYS_MS[bubbleIndex] ?? "0ms" }}
              >
                <small>{bubble.label}</small>
                <span>{bubble.text}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="ld-how-row">
          <div className="ld-how-t">
            <span className="n">3</span>
            <h3>Let go and it is typed</h3>
            <p>
              Release the keys and the text appears at your cursor, in whichever app you were
              already in.
            </p>
          </div>
          <div className="ld-vis ld-landvis">
            <div className="ld-minifield">
              <small>Message</small>
              <p key={langIndex}>{landedText}</p>
            </div>
            <BakBakMascot size={HOW_MASCOT_SIZE} mood="done" shouldFollow={false} />
          </div>
        </div>
      </div>
    </section>
  );
}
