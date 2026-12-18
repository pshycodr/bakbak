import type { ReactElement } from "react";
import { useEffect, useRef } from "react";

import { PILL_THEMES, PILL_TIMING } from "@/constants/pillMotion";
import { usePrefersReducedMotion } from "@/hooks";
import type { MascotDrawOptions, MascotMood, MascotProps } from "@/types";
import { cn } from "@/utils";
import { computeBlink, sampleMicLevel } from "@/utils/pillMath";
import { DEFAULT_MASCOT_OPTIONS, drawMascotOnCanvas, drawSpark } from "@/utils/pillPrimitives";

const SIZE_PX: Record<NonNullable<MascotProps["size"]>, number> = {
  sm: 56,
  md: 84,
  lg: 112,
  xl: 140,
};

const MAX_DPR = 2;
const MASCOT_RADIUS_RATIO = 0.28;
const MS_PER_SECOND = 1000;
const FLOAT_SPEED = 2.2;
const FLOAT_AMPLITUDE = 2.5;
const SPARK_SIZE_RATIO = 0.14;
const SPARK_OFFSET_X = 0.24;
const SPARK_OFFSET_Y = 0.22;
const SPARK_ALPHA = 0.95;
const LOOK_LISTEN = 0.7;
const LOOK_THINKING = 0.45;
const LOOK_IDLE = 0.15;
const GLOW_LISTEN = 0.85;
const GLOW_DONE = 0.7;
const GLOW_THINKING = 0.5;
const GLOW_IDLE = 0.25;

function getMoodOptions(mood: MascotMood, elapsed: number): MascotDrawOptions {
  const blink = computeBlink(elapsed);
  if (mood === "done") {
    return { ...DEFAULT_MASCOT_OPTIONS, eyeMode: "happy", look: 0, blink: 0, glow: GLOW_DONE };
  }
  if (mood === "listening") {
    const pulse = sampleMicLevel(elapsed);
    return {
      ...DEFAULT_MASCOT_OPTIONS,
      eyeMode: "open",
      look: LOOK_LISTEN,
      blink,
      glow: GLOW_LISTEN * pulse,
    };
  }
  if (mood === "thinking") {
    return {
      ...DEFAULT_MASCOT_OPTIONS,
      eyeMode: "open",
      look: LOOK_THINKING,
      blink,
      glow: GLOW_THINKING,
    };
  }
  return { ...DEFAULT_MASCOT_OPTIONS, eyeMode: "open", look: LOOK_IDLE, blink, glow: GLOW_IDLE };
}

export function Mascot({
  mood = "idle",
  size = "md",
  className,
  alt = "BakBak mascot",
}: MascotProps): ReactElement {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const isReduced = usePrefersReducedMotion();
  const boxSize = SIZE_PX[size];

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) {
      return () => undefined;
    }
    const context = canvas.getContext("2d");
    if (!context) {
      return () => undefined;
    }
    const dpr = Math.min(MAX_DPR, window.devicePixelRatio || 1);
    canvas.width = Math.round(boxSize * dpr);
    canvas.height = Math.round(boxSize * dpr);

    const theme = PILL_THEMES.light;
    const start = performance.now();
    let frameId = 0;

    const renderFrame = (now: number): void => {
      const elapsed = isReduced ? 0 : (now - start) / MS_PER_SECOND;
      const bob = isReduced ? 0 : Math.sin(elapsed * FLOAT_SPEED) * FLOAT_AMPLITUDE;
      const center = boxSize / 2;
      const scale = boxSize * MASCOT_RADIUS_RATIO;
      const options = getMoodOptions(mood, elapsed);

      context.setTransform(1, 0, 0, 1, 0, 0);
      context.clearRect(0, 0, canvas.width, canvas.height);
      context.setTransform(dpr, 0, 0, dpr, 0, 0);

      drawMascotOnCanvas(context, [center, center + bob, scale], { theme, draw: options });

      if (mood === "listening" || mood === "done") {
        const sparkLength = boxSize * SPARK_SIZE_RATIO;
        drawSpark(
          context,
          [
            center + boxSize * SPARK_OFFSET_X,
            center - boxSize * SPARK_OFFSET_Y + bob,
            sparkLength,
            PILL_TIMING.sparkAngleOne,
          ],
          { color: PILL_THEMES.dark.accentSpark, alpha: SPARK_ALPHA },
        );
      }

      if (!isReduced) {
        frameId = window.requestAnimationFrame(renderFrame);
      }
    };

    frameId = window.requestAnimationFrame(renderFrame);
    return () => {
      window.cancelAnimationFrame(frameId);
    };
  }, [boxSize, isReduced, mood]);

  return (
    <span
      className={cn("inline-flex shrink-0 items-center justify-center", className)}
      data-mood={mood}
      role={alt === "" ? undefined : "img"}
      aria-label={alt === "" ? undefined : alt}
      aria-hidden={alt === "" ? true : undefined}
      style={{ width: `${boxSize}px`, height: `${boxSize}px` }}
    >
      <canvas
        ref={canvasRef}
        style={{ width: `${boxSize}px`, height: `${boxSize}px`, display: "block" }}
      />
    </span>
  );
}
