import { ArrowUp } from "lucide-react";
import { useEffect, useState } from "react";
import type { ReactElement } from "react";

import { usePrefersReducedMotion } from "@/hooks";
import { cn } from "@/utils";

const BUTTON_SIZE = 52;
const RING_CENTER = BUTTON_SIZE / 2;
const RING_STROKE = 3;
const RING_RADIUS = (BUTTON_SIZE - RING_STROKE) / 2;
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;
const SCROLL_SHOW_THRESHOLD_PX = 280;
const ICON_SIZE = 20;
const ICON_STROKE = 2.25;

function readScrollProgress(): { progress: number; isVisible: boolean } {
  const scrollY = window.scrollY;
  const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
  const progress = maxScroll > 0 ? Math.min(1, Math.max(0, scrollY / maxScroll)) : 0;
  return { progress, isVisible: scrollY > SCROLL_SHOW_THRESHOLD_PX };
}

export function ScrollToTopButton(): ReactElement {
  const isReducedMotion = usePrefersReducedMotion();
  const [scrollState, setScrollState] = useState<{ progress: number; isVisible: boolean }>({
    progress: 0,
    isVisible: false,
  });

  useEffect(() => {
    let frameId = 0;

    const update = (): void => {
      frameId = 0;
      setScrollState(readScrollProgress());
    };

    const scheduleUpdate = (): void => {
      if (frameId === 0) {
        frameId = window.requestAnimationFrame(update);
      }
    };

    update();
    window.addEventListener("scroll", scheduleUpdate, { passive: true });
    window.addEventListener("resize", scheduleUpdate, { passive: true });

    return () => {
      if (frameId !== 0) {
        window.cancelAnimationFrame(frameId);
      }
      window.removeEventListener("scroll", scheduleUpdate);
      window.removeEventListener("resize", scheduleUpdate);
    };
  }, []);

  const dashOffset = RING_CIRCUMFERENCE * (1 - scrollState.progress);

  return (
    <button
      type="button"
      aria-label="Scroll to top"
      aria-hidden={!scrollState.isVisible}
      tabIndex={scrollState.isVisible ? 0 : -1}
      onClick={() => {
        window.scrollTo({ top: 0, behavior: isReducedMotion ? "auto" : "smooth" });
      }}
      className={cn(
        "fixed right-5 z-40 grid h-[52px] w-[52px] place-items-center rounded-full bg-cream/95 text-ink shadow-[0_14px_30px_-10px_rgba(6,22,42,0.3)] backdrop-blur-md transition-[opacity,transform,background-color] duration-200 ease-[cubic-bezier(0.22,1,0.36,1)] active:scale-95 sm:right-6",
        import.meta.env.DEV ? "bottom-[76px] sm:bottom-[82px]" : "bottom-5 sm:bottom-6",
        "hover:bg-white",
        scrollState.isVisible
          ? "pointer-events-auto scale-100 opacity-100"
          : "pointer-events-none scale-90 opacity-0",
      )}
    >
      <svg
        width={BUTTON_SIZE}
        height={BUTTON_SIZE}
        viewBox={`0 0 ${BUTTON_SIZE} ${BUTTON_SIZE}`}
        className="pointer-events-none absolute inset-0 -rotate-90 overflow-visible"
        aria-hidden="true"
      >
        <circle
          cx={RING_CENTER}
          cy={RING_CENTER}
          r={RING_RADIUS}
          fill="none"
          stroke="rgba(6, 22, 42, 0.14)"
          strokeWidth={RING_STROKE}
        />
        <circle
          cx={RING_CENTER}
          cy={RING_CENTER}
          r={RING_RADIUS}
          fill="none"
          stroke="var(--color-green-deep)"
          strokeWidth={RING_STROKE}
          strokeLinecap="round"
          strokeDasharray={RING_CIRCUMFERENCE}
          strokeDashoffset={dashOffset}
        />
      </svg>
      <ArrowUp
        size={ICON_SIZE}
        strokeWidth={ICON_STROKE}
        className="relative z-10"
        aria-hidden="true"
      />
    </button>
  );
}
