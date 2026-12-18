import type { ReactElement } from "react";
import { useRef } from "react";

import { PILL_DIMENSIONS } from "@/constants/pillMotion";
import { usePillCanvas, usePrefersReducedMotion } from "@/hooks";
import type { FloatingPillProps } from "@/types";
import { cn, getPillLabel } from "@/utils";

const SCALE_SM = 0.88;

export function FloatingPill({
  state,
  transcript = "",
  transcriptFontClass,
  label,
  isVisible = true,
  size = "md",
  className,
}: FloatingPillProps): ReactElement {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const isReduced = usePrefersReducedMotion();
  const isShown = isVisible && state !== "idle";
  const isListening = state === "listening";
  const hasTranscript = isListening && transcript.length > 0;
  const pillLabel = label ?? getPillLabel(state);
  const scale = size === "sm" ? SCALE_SM : 1;
  const displayWidth = Math.round(PILL_DIMENSIONS.width * scale);
  const displayHeight = Math.round(PILL_DIMENSIONS.height * scale);

  usePillCanvas(canvasRef, { state, pillLabel, scale, isShown, isReduced });

  return (
    <div
      className={cn("pill-wrap", `pill-wrap--${size}`, className)}
      data-visible={isShown}
      data-state={state}
      aria-hidden={!isShown}
    >
      {hasTranscript ? (
        <div className={cn("pill-transcript", transcriptFontClass)} aria-live="polite">
          <span>{transcript}</span>
          <span className="pill-caret" aria-hidden="true" />
        </div>
      ) : null}
      <div
        className="overflow-hidden rounded-full shadow-pill"
        role="status"
        aria-live="polite"
        aria-label={pillLabel}
        style={{ width: `${displayWidth}px`, height: `${displayHeight}px` }}
      >
        <canvas
          ref={canvasRef}
          style={{ width: `${displayWidth}px`, height: `${displayHeight}px`, display: "block" }}
        />
      </div>
    </div>
  );
}
