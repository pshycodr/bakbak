import { useEffect, useRef, useState } from "react";
import type { ReactElement } from "react";

import { RACE_SENTENCE } from "@/constants/sections";
import { useInView } from "@/hooks";

const TICK_MS = 38;
const PAUSE_TICKS = 45;
const VOICE_STEP = 3;

export function RaceSection(): ReactElement {
  const { ref, isInView } = useInView();
  const [typedCount, setTypedCount] = useState<number>(0);
  const [voiceCount, setVoiceCount] = useState<number>(0);
  const pauseRef = useRef<number>(0);

  const total = RACE_SENTENCE.length;
  const isBothDone = typedCount >= total && voiceCount >= total;

  useEffect(() => {
    if (!isInView) {
      return undefined;
    }

    const timer = window.setInterval(() => {
      if (isBothDone) {
        pauseRef.current += 1;
        if (pauseRef.current >= PAUSE_TICKS) {
          pauseRef.current = 0;
          setTypedCount(0);
          setVoiceCount(0);
        }
        return;
      }

      setTypedCount((prev) => Math.min(total, prev + 1));
      setVoiceCount((prev) => Math.min(total, prev + VOICE_STEP));
    }, TICK_MS);

    return () => {
      window.clearInterval(timer);
    };
  }, [isInView, isBothDone, total]);

  const voiceRatio = total > 0 ? voiceCount / total : 0;
  const typedRatio = total > 0 ? typedCount / total : 0;

  return (
    <section className="ld-sec ld-wrap" ref={ref}>
      <h2 className="ld-h2">Talking beats typing by three to one.</h2>
      <p className="ld-lede">
        Same sentence, side by side. Speaking finishes while the keyboard is still on line one.
      </p>

      <div className="ld-races">
        <div className="ld-race fast">
          <div className="ld-race-h">
            <b>BakBak</b>
            <span>~150 wpm</span>
          </div>
          <p>
            {RACE_SENTENCE.slice(0, voiceCount)}
            {voiceCount < total && <i />}
          </p>
          {voiceCount >= total && <em className="ld-fin">Done</em>}
          <div className="ld-bar">
            <u style={{ transform: `scaleX(${voiceRatio})` }} />
          </div>
        </div>

        <div className="ld-race">
          <div className="ld-race-h">
            <b>Keyboard</b>
            <span>~45 wpm</span>
          </div>
          <p>
            {RACE_SENTENCE.slice(0, typedCount)}
            {typedCount < total && <i />}
          </p>
          {typedCount >= total && <em className="ld-fin">Done</em>}
          <div className="ld-bar">
            <u style={{ transform: `scaleX(${typedRatio})` }} />
          </div>
        </div>
      </div>

      <small className="ld-fine">
        Simulated at average typing and speaking speeds (~45 vs ~150 words a minute).
      </small>
    </section>
  );
}
