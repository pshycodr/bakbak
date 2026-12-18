import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import { BentoControlsTile } from "@/components/sections/bento/BentoControlsTile";
import { BentoKeysTile } from "@/components/sections/bento/BentoKeysTile";
import { BentoScriptsTile } from "@/components/sections/bento/BentoScriptsTile";
import { BentoStatTile } from "@/components/sections/bento/BentoStatTile";
import { BentoWindowTile } from "@/components/sections/bento/BentoWindowTile";
import { BENTO_SCRIPT_ITEMS, BENTO_SCRIPTS_CYCLE_MS } from "@/constants/bento";
import { useInView, usePrefersReducedMotion } from "@/hooks";

export function FeaturesSection(): ReactElement {
  const { ref, isInView } = useInView();
  const isReducedMotion = usePrefersReducedMotion();
  const [scriptIndex, setScriptIndex] = useState<number>(0);

  useEffect(() => {
    if (!isInView || isReducedMotion) {
      return undefined;
    }

    const timer = window.setInterval(() => {
      setScriptIndex((prev) => (prev + 1) % BENTO_SCRIPT_ITEMS.length);
    }, BENTO_SCRIPTS_CYCLE_MS);

    return () => {
      window.clearInterval(timer);
    };
  }, [isInView, isReducedMotion]);

  const activeScript = BENTO_SCRIPT_ITEMS[scriptIndex] ?? BENTO_SCRIPT_ITEMS[0];
  const wordmark = activeScript ? activeScript.wordmark : "BakBak";

  return (
    <section className="ld-sec ld-wrap" ref={ref}>
      <h2 className="ld-h2">Built to stay out of your way.</h2>
      <p className="ld-lede">
        Write inside any focused app, mix languages naturally, and keep every word on your own
        machine.
      </p>

      <div className="ld-feat ld-bento">
        <BentoWindowTile isInView={isInView} />
        <BentoStatTile
          wordmark={wordmark}
          onAdvance={() => {
            setScriptIndex((prev) => (prev + 1) % BENTO_SCRIPT_ITEMS.length);
          }}
        />
        <BentoKeysTile isInView={isInView} />
        <BentoScriptsTile
          scriptIndex={scriptIndex}
          onSelectScript={(nextIndex) => {
            setScriptIndex(nextIndex);
          }}
        />
        <BentoControlsTile />
      </div>
    </section>
  );
}
