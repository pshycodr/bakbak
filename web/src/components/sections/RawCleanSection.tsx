import { Check } from "lucide-react";
import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import { FloatingPill } from "@/components/pill/FloatingPill";
import { RAW_CLEAN_SAMPLES } from "@/constants/sections";
import { useInView } from "@/hooks";

const CHAR_TICK_MS = 28;
const CLEAN_PAUSE_MS = 2200;
const TAG_DELAY_MS = 250;

export function RawCleanSection(): ReactElement {
  const { ref, isInView } = useInView();
  const [sampleIndex, setSampleIndex] = useState<number>(0);
  const [rawLength, setRawLength] = useState<number>(0);
  const [showClean, setShowClean] = useState<boolean>(false);
  const [showTags, setShowTags] = useState<boolean>(false);

  const sample = RAW_CLEAN_SAMPLES[sampleIndex] ?? RAW_CLEAN_SAMPLES[0];
  const rawText = sample ? sample.raw : "";
  const cleanText = sample ? sample.clean : "";
  const isRawDone = rawLength >= rawText.length;

  useEffect(() => {
    if (!isInView) {
      return undefined;
    }

    if (!isRawDone) {
      const timer = window.setInterval(() => {
        setRawLength((prev) => prev + 1);
      }, CHAR_TICK_MS);
      return () => {
        window.clearInterval(timer);
      };
    }

    if (!showClean) {
      const cleanTimer = window.setTimeout(() => {
        setShowClean(true);
      }, TAG_DELAY_MS);
      return () => {
        window.clearTimeout(cleanTimer);
      };
    }

    if (!showTags) {
      const tagTimer = window.setTimeout(() => {
        setShowTags(true);
      }, TAG_DELAY_MS);
      return () => {
        window.clearTimeout(tagTimer);
      };
    }

    const nextTimer = window.setTimeout(() => {
      setSampleIndex((prev) => (prev + 1) % RAW_CLEAN_SAMPLES.length);
      setRawLength(0);
      setShowClean(false);
      setShowTags(false);
    }, CLEAN_PAUSE_MS);

    return () => {
      window.clearTimeout(nextTimer);
    };
  }, [isInView, isRawDone, showClean, showTags]);

  return (
    <section className="ld-sec ld-wrap" ref={ref}>
      <h2 className="ld-h2">Speak freely. It cleans up.</h2>
      <p className="ld-lede">
        Talk the way a thought comes out. BakBak adds punctuation and capitalization before pasting
        so your message is ready to send.
      </p>

      <div className="ld-rc">
        <div className="ld-rc-card raw">
          <small>What you said</small>
          <p>
            {rawText.slice(0, rawLength)}
            {!isRawDone && <i />}
          </p>
        </div>

        <div className="ld-rc-mid">
          <FloatingPill state={isRawDone ? "done" : "listening"} size="sm" />
        </div>

        <div className="ld-rc-card clean">
          <small>What BakBak pastes</small>
          <p key={sampleIndex}>{showClean ? cleanText : "..."}</p>
          <div
            className={`mt-auto flex items-center justify-between border-t border-ink/12 pt-3 text-xs font-semibold text-ink/65 transition-opacity duration-300 ${
              showTags ? "opacity-100" : "opacity-0"
            }`}
          >
            <span className="inline-flex items-center gap-1.5 text-ink/80">
              <Check size={14} strokeWidth={2.5} aria-hidden="true" />
              Capital letters &amp; punctuation applied
            </span>
            <span>Ready to send</span>
          </div>
        </div>
      </div>
    </section>
  );
}
