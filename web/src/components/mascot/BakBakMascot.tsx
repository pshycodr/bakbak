import { useEffect, useId, useRef } from "react";
import type { ReactElement } from "react";

import { MascotEyes } from "@/components/mascot/MascotEyes";
import { MASCOT_BAR_SPECS } from "@/constants/sections";
import { usePrefersReducedMotion } from "@/hooks";
import type { BakBakMascotProps } from "@/types";

const DEFAULT_MASCOT_SIZE = 180;
const VIEWBOX_SIZE = 1019;
const VIEWBOX_HEIGHT = 1024;
const EYE_ANCHOR_X = 0.45;
const EYE_ANCHOR_Y = 0.38;
const TRACK_RADIUS = 300;
const MAX_EYE_SHIFT = 24;
const BAR_CENTER_Y = 590;
const BAR_MIN_HEIGHT = 40;
const BAR_WIDTH = 39;
const BAR_RADIUS = 19.5;
const MS_PER_SECOND = 1000;
const INITIAL_FRAME_MS = 400;
const LISTEN_BASE = 0.35;
const LISTEN_AMP = 0.65;
const LISTEN_FREQ_A = 4.7;
const LISTEN_FREQ_B = 7.9;
const LISTEN_WEIGHT_A = 0.6;
const LISTEN_WEIGHT_B = 0.4;
const LISTEN_PHASE_A = 0.5;
const LISTEN_PHASE_B = 0.3;
const THINK_BASE = 0.14;
const THINK_AMP = 0.3;
const THINK_FREQ = 6;
const THINK_PHASE = 0.9;
const IDLE_LEVEL = 0.14;

function computeBarLevel(mode: string, seconds: number, barIndex: number): number {
  if (mode === "listening") {
    const wave =
      Math.sin(seconds * LISTEN_FREQ_A - barIndex * LISTEN_PHASE_A) * LISTEN_WEIGHT_A +
      Math.sin(seconds * LISTEN_FREQ_B - barIndex * LISTEN_PHASE_B) * LISTEN_WEIGHT_B;
    return LISTEN_BASE + LISTEN_AMP * Math.abs(wave);
  }
  if (mode === "thinking") {
    return (
      THINK_BASE + THINK_AMP * Math.max(0, Math.sin(seconds * THINK_FREQ - barIndex * THINK_PHASE))
    );
  }
  return IDLE_LEVEL;
}

export function BakBakMascot({
  size = DEFAULT_MASCOT_SIZE,
  mood = "idle",
  isTalking = false,
  shouldFollow = true,
  className = "",
}: BakBakMascotProps): ReactElement {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const eyesRef = useRef<SVGGElement | null>(null);
  const barsRef = useRef<SVGGElement | null>(null);
  const isReducedMotion = usePrefersReducedMotion();
  const gradientId = useId().replace(/:/g, "");
  const activeMood = isTalking ? "listening" : mood;

  useEffect(() => {
    if (!shouldFollow) {
      return undefined;
    }

    const handleMove = (event: PointerEvent): void => {
      const svgNode = svgRef.current;
      const eyesNode = eyesRef.current;
      if (!svgNode || !eyesNode) {
        return;
      }
      const rect = svgNode.getBoundingClientRect();
      const dx = event.clientX - (rect.left + rect.width * EYE_ANCHOR_X);
      const dy = event.clientY - (rect.top + rect.height * EYE_ANCHOR_Y);
      const distance = Math.hypot(dx, dy) || 1;
      const shift = Math.min(1, distance / TRACK_RADIUS) * MAX_EYE_SHIFT;
      eyesNode.style.translate = `${(dx / distance) * shift}px ${(dy / distance) * shift}px`;
    };

    window.addEventListener("pointermove", handleMove, { passive: true });
    return () => {
      window.removeEventListener("pointermove", handleMove);
    };
  }, [shouldFollow]);

  useEffect(() => {
    let frameId = 0;

    const isDynamicBars = activeMood === "listening" || activeMood === "thinking";
    const renderFrame = (now: number): void => {
      const barsGroup = barsRef.current;
      if (barsGroup) {
        const seconds = now / MS_PER_SECOND;
        const barNodes = Array.from(barsGroup.children);
        for (let barIndex = 0; barIndex < barNodes.length; barIndex += 1) {
          const rectNode = barNodes[barIndex];
          const spec = MASCOT_BAR_SPECS[barIndex];
          if (!rectNode || !spec) {
            continue;
          }
          const level = computeBarLevel(activeMood, seconds, barIndex);
          const height = Math.max(BAR_MIN_HEIGHT, spec.maxHeight * level);
          rectNode.setAttribute("y", String(BAR_CENTER_Y - height / 2));
          rectNode.setAttribute("height", String(height));
        }
      }

      if (!isReducedMotion && isDynamicBars && now !== INITIAL_FRAME_MS) {
        frameId = window.requestAnimationFrame(renderFrame);
      }
    };

    renderFrame(INITIAL_FRAME_MS);
    if (!isReducedMotion && isDynamicBars) {
      frameId = window.requestAnimationFrame(renderFrame);
    }

    return () => {
      window.cancelAnimationFrame(frameId);
    };
  }, [activeMood, isReducedMotion]);

  const height = Math.round((size * VIEWBOX_HEIGHT) / VIEWBOX_SIZE);
  const closedGradId = `${gradientId}-closed`;
  const isMouthOpen = activeMood === "listening" || activeMood === "thinking";

  return (
    <svg
      ref={svgRef}
      className={`ld-mascot ${activeMood} ${isMouthOpen ? "is-open" : "is-closed"} ${className}`.trim()}
      width={size}
      height={height}
      viewBox="0 0 1019 1024"
      role="img"
      aria-label={`BakBak mascot, ${activeMood}`}
    >
      <defs>
        <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="#8AF857" />
          <stop offset="1" stopColor="#3ACC74" />
        </linearGradient>
        <linearGradient
          id={closedGradId}
          x1="170"
          y1="715"
          x2="660"
          y2="730"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0" stopColor="#1F8A4C" />
          <stop offset="0.55" stopColor="#3ACC74" />
          <stop offset="1" stopColor="#8AF857" />
        </linearGradient>
      </defs>
      <g className="rig">
        <g className="ld-mascot-closed">
          <circle cx="429" cy="453" r="292" fill={`url(#${closedGradId})`} />
          <path d="M257 637 Q208 745 227 791 Q325 745 417 705 Z" fill="#3ACC74" />
          <circle cx="466" cy="410" r="270" fill="#FAF7EC" />
        </g>
        <g className="ld-mascot-open">
          <image href="/brand/body.png" width="1019" height="1024" />
          <image className="sparks" href="/brand/sparks.png" width="1019" height="1024" />
        </g>
        <MascotEyes isDone={activeMood === "done"} eyesRef={eyesRef} />
      </g>
      <g ref={barsRef} className="ld-mascot-bars" fill={`url(#${gradientId})`}>
        {MASCOT_BAR_SPECS.map((spec) => (
          <rect key={spec.x} x={spec.x} width={BAR_WIDTH} rx={BAR_RADIUS} y="540" height="90" />
        ))}
      </g>
    </svg>
  );
}
