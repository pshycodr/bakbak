import { PILL_BAR_SHAPE, PILL_DIMENSIONS, PILL_TIMING } from "@/constants/pillMotion";
import type { PillRenderRequest, PillTheme } from "@/types";
import {
  clampUnit,
  computeBlink,
  easeInOutCubic,
  easeOutBack,
  easeOutCubic,
  hexWithAlpha,
  lerpValue,
} from "@/utils/pillMath";
import {
  DEFAULT_MASCOT_OPTIONS,
  drawMascotOnCanvas,
  drawPartialPolyline,
  drawPillBackground,
  drawPillLabel,
  drawRoundedRect,
  drawSpark,
  drawVerticalBar,
} from "@/utils/pillPrimitives";

const BAR_COUNT = 5;
const BAR_GAP = 12;
const BAR_WIDTH = 6;
const BASE_BAR_HEIGHT = 5;
const MAX_BAR_SWING = 34;
const HALF = 0.5;

function drawDoneTrace(request: PillRenderRequest, traceProgress: number): void {
  const { context, elapsed, theme } = request;
  const traceDur = 0.9;
  const fadeStart = 1.4;
  const fadeDur = 0.6;
  const minOutlineAlpha = 0.3;
  const tintPeak = 0.14;
  const tintFade = 0.7;
  const strokeWidth = 2.4;
  const strokeInset = 1.2;
  const perimeter =
    2 * (PILL_DIMENSIONS.width - 1 - 2 * PILL_DIMENSIONS.radius) +
    Math.PI * 2 * PILL_DIMENSIONS.radius;

  context.fillStyle = hexWithAlpha(
    theme.accentPrimary,
    tintPeak * (1 - clampUnit((elapsed - traceDur) / tintFade)) * traceProgress,
  );
  drawRoundedRect(
    context,
    [HALF, HALF, PILL_DIMENSIONS.width - 1, PILL_DIMENSIONS.height - 1],
    PILL_DIMENSIONS.radius,
  );
  context.fill();

  context.save();
  context.setLineDash([perimeter * traceProgress, perimeter]);
  context.lineCap = "round";
  context.strokeStyle = theme.accentPrimary;
  context.globalAlpha =
    elapsed > fadeStart
      ? lerpValue(1, minOutlineAlpha, clampUnit((elapsed - fadeStart) / fadeDur))
      : 1;
  context.lineWidth = strokeWidth;
  drawRoundedRect(
    context,
    [
      strokeInset,
      strokeInset,
      PILL_DIMENSIONS.width - strokeInset * 2,
      PILL_DIMENSIONS.height - strokeInset * 2,
    ],
    PILL_DIMENSIONS.radius - tintFade,
  );
  context.stroke();
  context.restore();
}

export function drawDone(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  const traceDur = 0.9;
  const hopStart = 0.8;
  const hopDur = 0.3;
  const hopStretch = 0.08;
  const hopSquash = 0.05;
  const tickStart = 0.7;
  const tickDur = 0.35;
  const tickWidth = 3;
  const labelStart = 0.5;
  const labelDur = 0.3;

  drawPillBackground(context, theme, { tintAlpha: 0, borderColor: null, shouldSkipBackground });
  if (!shouldSkipBackground) {
    drawDoneTrace(request, easeInOutCubic(clampUnit(elapsed / traceDur)));
  }

  const hopWave = Math.sin(clampUnit((elapsed - hopStart) / hopDur) * Math.PI);
  drawMascotOnCanvas(
    context,
    [PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY, PILL_DIMENSIONS.mascotScale],
    {
      theme,
      draw: {
        ...DEFAULT_MASCOT_OPTIONS,
        eyeMode: "happy",
        scaleY: 1 + hopStretch * hopWave,
        scaleX: 1 - hopSquash * hopWave,
      },
    },
  );

  context.save();
  context.strokeStyle = theme.accentPrimary;
  context.lineWidth = tickWidth;
  context.lineCap = "round";
  context.lineJoin = "round";
  const centerX = PILL_DIMENSIONS.valueCenterX;
  const tickLeft = 6;
  const tickTop = 27;
  const tickMidX = 1.5;
  const tickMidY = 31.5;
  const tickRight = 6.5;
  const tickEndY = 21.5;
  drawPartialPolyline(
    context,
    [
      [centerX - tickLeft, tickTop],
      [centerX - tickMidX, tickMidY],
      [centerX + tickRight, tickEndY],
    ],
    easeOutCubic(clampUnit((elapsed - tickStart) / tickDur)),
  );
  context.restore();
  drawPillLabel(context, theme, {
    text: labelText,
    alpha: clampUnit((elapsed - labelStart) / labelDur),
  });
}

function drawErrorBars(context: CanvasRenderingContext2D, theme: PillTheme, elapsed: number): void {
  const fallBase = 0.1;
  const fallStep = 0.05;
  const fallDur = 0.4;
  const minBar = 3;
  const barTop = 6;
  const swing = 30;
  for (let barIndex = 0; barIndex < BAR_COUNT; barIndex += 1) {
    const shape = PILL_BAR_SHAPE[barIndex] ?? HALF;
    const progress = easeInOutCubic(
      clampUnit((elapsed - fallBase - barIndex * fallStep) / fallDur),
    );
    const barHeight = lerpValue(barTop + swing * shape, minBar, progress);
    const centerX = PILL_DIMENSIONS.valueCenterX + (barIndex - 2) * BAR_GAP;
    if (progress < 1) {
      drawVerticalBar(context, theme, {
        box: [centerX, PILL_DIMENSIONS.centerY, BAR_WIDTH, barHeight],
        alpha: 1 - progress,
      });
    }
    context.save();
    context.globalAlpha = progress;
    context.fillStyle = theme.error;
    const clampedHeight = Math.max(barHeight, BAR_WIDTH);
    drawRoundedRect(
      context,
      [
        centerX - BAR_WIDTH / 2,
        PILL_DIMENSIONS.centerY - clampedHeight / 2,
        BAR_WIDTH,
        clampedHeight,
      ],
      BAR_WIDTH / 2,
    );
    context.fill();
    context.restore();
  }
}

export function drawError(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  const droopDur = 0.5;
  const sadThreshold = 0.3;
  const tilt = -0.14;
  const squash = 0.04;
  const sparkLength = 10;
  const sparkX = 52;
  const sparkY = 12;
  const tintAlpha = 0.06;
  const borderAlpha = 0.45;

  drawPillBackground(context, theme, {
    tintAlpha,
    borderColor: hexWithAlpha(theme.error, borderAlpha),
    shouldSkipBackground,
  });
  const droop = easeOutCubic(clampUnit(elapsed / droopDur));
  drawMascotOnCanvas(
    context,
    [PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY + 2 * droop, PILL_DIMENSIONS.mascotScale],
    {
      theme,
      draw: {
        ...DEFAULT_MASCOT_OPTIONS,
        eyeMode: droop > sadThreshold ? "sad" : "open",
        rotation: tilt * droop,
        scaleY: 1 - squash * droop,
      },
    },
  );
  drawErrorBars(context, theme, elapsed);
  drawSpark(
    context,
    [
      sparkX,
      sparkY,
      sparkLength * easeOutBack(clampUnit((elapsed - sadThreshold) / sadThreshold)),
      PILL_TIMING.sparkAngleOne,
    ],
    { color: theme.error },
  );
  drawPillLabel(context, theme, { text: labelText });
}

export function drawNoSpeech(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  const settle = easeInOutCubic(clampUnit(elapsed / PILL_TIMING.noSpeechDuration));
  const sink = 1.5;
  const blinkMax = 0.92;
  const lookLeft = -0.4;
  const startRatio = 0.6;
  const minBar = 3;
  const endAlpha = 0.35;
  const labelAlpha = 0.8;

  drawPillBackground(context, theme, { tintAlpha: 0, borderColor: null, shouldSkipBackground });
  drawMascotOnCanvas(
    context,
    [PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY + sink * settle, PILL_DIMENSIONS.mascotScale],
    {
      theme,
      draw: { ...DEFAULT_MASCOT_OPTIONS, blink: blinkMax * settle, look: lookLeft * settle },
    },
  );
  for (let barIndex = 0; barIndex < BAR_COUNT; barIndex += 1) {
    const shape = PILL_BAR_SHAPE[barIndex] ?? HALF;
    const barHeight = lerpValue(
      BASE_BAR_HEIGHT + MAX_BAR_SWING * shape * startRatio,
      minBar,
      settle,
    );
    const centerX = PILL_DIMENSIONS.valueCenterX + (barIndex - 2) * BAR_GAP;
    drawVerticalBar(context, theme, {
      box: [centerX, PILL_DIMENSIONS.centerY, BAR_WIDTH, barHeight],
      alpha: lerpValue(1, endAlpha, settle),
    });
  }
  drawPillLabel(context, theme, { text: labelText, alpha: labelAlpha });
}

export function drawLoading(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  const ringRadius = 21;
  const ringWidth = 3;
  const mascotScale = 10.5;
  const lookMid = 0.5;
  const textXOffset = 4;
  const percentBase = 100;
  const minArc = 0.02;

  drawPillBackground(context, theme, { tintAlpha: 0, borderColor: null, shouldSkipBackground });
  const loopElapsed =
    ((elapsed % PILL_TIMING.loadingLoop) + PILL_TIMING.loadingLoop) % PILL_TIMING.loadingLoop;
  const progress = easeInOutCubic(clampUnit(loopElapsed / PILL_TIMING.loadingFill));
  context.lineWidth = ringWidth;
  context.strokeStyle = theme.faint;
  context.beginPath();
  context.arc(PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY, ringRadius, 0, Math.PI * 2);
  context.stroke();

  context.strokeStyle = theme.accentPrimary;
  context.lineCap = "round";
  context.beginPath();
  context.arc(
    PILL_DIMENSIONS.mascotX,
    PILL_DIMENSIONS.mascotY,
    ringRadius,
    -Math.PI / 2,
    -Math.PI / 2 + Math.max(minArc, progress * Math.PI * 2),
  );
  context.stroke();

  drawMascotOnCanvas(context, [PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY, mascotScale], {
    theme,
    draw: { ...DEFAULT_MASCOT_OPTIONS, look: lookMid, blink: computeBlink(elapsed) },
  });
  context.fillStyle = theme.fg;
  context.font = "700 15px Figtree, system-ui, sans-serif";
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.fillText(
    `${Math.round(progress * percentBase)}%`,
    PILL_DIMENSIONS.valueCenterX + textXOffset,
    PILL_DIMENSIONS.centerY + HALF,
  );
  drawPillLabel(context, theme, { text: labelText });
}
