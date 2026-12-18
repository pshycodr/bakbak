import { useEffect, useRef } from "react";

import { PILL_DIMENSIONS, PILL_THEMES } from "@/constants/pillMotion";
import type { PillState, TransitionTracker, UsePillCanvasOptions } from "@/types";
import { getPillLabel } from "@/utils";
import { clampUnit, easeOutCubic } from "@/utils/pillMath";
import { drawPillBackground, drawRoundedRect } from "@/utils/pillPrimitives";
import { drawPillState } from "@/utils/pillStateDrawers";

const MAX_DPR = 2;
const REDUCED_FRAME_TIME = 1.1;
const MS_PER_SECOND = 1000;

function renderBufferState(options: {
  buffer: HTMLCanvasElement;
  state: PillState;
  elapsed: number;
  pixelScale: number;
  labelText: string;
}): void {
  const ctx = options.buffer.getContext("2d");
  if (!ctx) {
    return;
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, options.buffer.width, options.buffer.height);
  ctx.setTransform(options.pixelScale, 0, 0, options.pixelScale, 0, 0);
  drawPillState({
    context: ctx,
    state: options.state,
    elapsed: options.elapsed,
    theme: PILL_THEMES.dark,
    labelText: options.labelText,
    shouldSkipBackground: true,
  });
}

function drawTransitionFrame(options: {
  context: CanvasRenderingContext2D;
  bufferA: HTMLCanvasElement;
  bufferB: HTMLCanvasElement;
  tracker: TransitionTracker;
  now: number;
  pixelScale: number;
  pillLabel: string;
}): void {
  const { context, bufferA, bufferB, tracker, now, pixelScale, pillLabel } = options;
  if (tracker.previousState === null) {
    return;
  }
  const elapsed = Math.max(0, (now - tracker.stateStartedAt) / MS_PER_SECOND);
  const prevElapsed = (now - tracker.previousStartedAt) / MS_PER_SECOND;
  renderBufferState({
    buffer: bufferA,
    state: tracker.previousState,
    elapsed: prevElapsed,
    pixelScale,
    labelText: getPillLabel(tracker.previousState),
  });
  renderBufferState({
    buffer: bufferB,
    state: tracker.currentState,
    elapsed,
    pixelScale,
    labelText: pillLabel,
  });
  drawPillBackground(context, PILL_THEMES.dark, {
    tintAlpha: 0,
    borderColor: null,
    shouldSkipBackground: false,
  });
  const eased = easeOutCubic(clampUnit(elapsed / PILL_DIMENSIONS.transitionDuration));
  context.globalAlpha = 1 - eased;
  context.drawImage(
    bufferA,
    0,
    -eased * PILL_DIMENSIONS.slideDistance,
    PILL_DIMENSIONS.width,
    PILL_DIMENSIONS.height,
  );
  context.globalAlpha = eased;
  context.drawImage(
    bufferB,
    0,
    (1 - eased) * PILL_DIMENSIONS.slideDistance,
    PILL_DIMENSIONS.width,
    PILL_DIMENSIONS.height,
  );
  context.globalAlpha = 1;
}

function createBuffer(width: number, height: number): HTMLCanvasElement {
  const buffer = document.createElement("canvas");
  buffer.width = width;
  buffer.height = height;
  return buffer;
}

function drawPillFrame(options: {
  context: CanvasRenderingContext2D;
  canvas: HTMLCanvasElement;
  bufferA: HTMLCanvasElement;
  bufferB: HTMLCanvasElement;
  tracker: TransitionTracker;
  now: number;
  pixelScale: number;
  pillLabel: string;
  isReduced: boolean;
}): void {
  const { context, canvas, bufferA, bufferB, tracker, now, pixelScale, pillLabel, isReduced } =
    options;
  const elapsed = isReduced
    ? REDUCED_FRAME_TIME
    : Math.max(0, (now - tracker.stateStartedAt) / MS_PER_SECOND);
  const isTransitioning =
    !isReduced && tracker.previousState !== null && elapsed < PILL_DIMENSIONS.transitionDuration;

  context.setTransform(1, 0, 0, 1, 0, 0);
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.setTransform(pixelScale, 0, 0, pixelScale, 0, 0);
  context.save();
  drawRoundedRect(
    context,
    [0, 0, PILL_DIMENSIONS.width, PILL_DIMENSIONS.height],
    PILL_DIMENSIONS.height / 2,
  );
  context.clip();
  if (isTransitioning) {
    drawTransitionFrame({ context, bufferA, bufferB, tracker, now, pixelScale, pillLabel });
  } else {
    drawPillState({
      context,
      state: tracker.currentState,
      elapsed,
      theme: PILL_THEMES.dark,
      labelText: pillLabel,
      shouldSkipBackground: false,
    });
  }
  context.restore();
}

function startPillLoop(
  canvas: HTMLCanvasElement,
  trackerRef: { current: TransitionTracker },
  options: UsePillCanvasOptions,
): () => void {
  const context = canvas.getContext("2d");
  if (!context) {
    return () => undefined;
  }
  const dpr = Math.min(MAX_DPR, window.devicePixelRatio || 1);
  const pixelScale = options.scale * dpr;
  canvas.width = Math.round(PILL_DIMENSIONS.width * pixelScale);
  canvas.height = Math.round(PILL_DIMENSIONS.height * pixelScale);
  const bufferA = createBuffer(canvas.width, canvas.height);
  const bufferB = createBuffer(canvas.width, canvas.height);
  let frameId = 0;

  const renderFrame = (now: number): void => {
    drawPillFrame({
      context,
      canvas,
      bufferA,
      bufferB,
      tracker: trackerRef.current,
      now,
      pixelScale,
      pillLabel: options.pillLabel,
      isReduced: options.isReduced,
    });
    if (!options.isReduced && options.isShown) {
      frameId = window.requestAnimationFrame(renderFrame);
    }
  };

  frameId = window.requestAnimationFrame(renderFrame);
  return () => {
    window.cancelAnimationFrame(frameId);
  };
}

export function usePillCanvas(
  canvasRef: { current: HTMLCanvasElement | null },
  options: UsePillCanvasOptions,
): void {
  const { state, pillLabel, scale, isShown, isReduced } = options;
  const trackerRef = useRef<TransitionTracker>({
    currentState: state,
    previousState: null,
    stateStartedAt: 0,
    previousStartedAt: 0,
  });

  useEffect(() => {
    const now = performance.now();
    const tracker = trackerRef.current;
    if (tracker.stateStartedAt === 0) {
      tracker.stateStartedAt = now;
      tracker.previousStartedAt = now;
    }
    if (tracker.currentState !== state) {
      tracker.previousState = tracker.currentState === "idle" ? null : tracker.currentState;
      tracker.previousStartedAt = tracker.stateStartedAt;
      tracker.currentState = state;
      tracker.stateStartedAt = now;
    }
  }, [state]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) {
      return () => undefined;
    }
    return startPillLoop(canvas, trackerRef, { state, pillLabel, scale, isShown, isReduced });
  }, [canvasRef, isReduced, isShown, pillLabel, scale, state]);
}
