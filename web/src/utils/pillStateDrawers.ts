import {
  PILL_BAR_SHAPE,
  PILL_CHIP_ROWS,
  PILL_DIMENSIONS,
  PILL_TIMING,
} from "@/constants/pillMotion";
import type { PillRenderRequest, PillState, PillTheme } from "@/types";
import {
  clampUnit,
  computeBlink,
  easeInOutCubic,
  hexWithAlpha,
  lerpValue,
  mixHex,
  pseudoHash,
  sampleMicLevel,
  wrapModulo,
} from "@/utils/pillMath";
import { drawDone, drawError, drawLoading, drawNoSpeech } from "@/utils/pillOutcomeDrawers";
import {
  DEFAULT_MASCOT_OPTIONS,
  drawMascotOnCanvas,
  drawPillBackground,
  drawPillLabel,
  drawRoundedRect,
  drawVerticalBar,
} from "@/utils/pillPrimitives";

const BAR_COUNT = 5;
const BAR_GAP = 12;
const CLEAN_BAR_GAP = 13;
const BAR_WIDTH = 6;
const BASE_BAR_HEIGHT = 5;
const MAX_BAR_SWING = 34;
const BAR_DELAY_STEP = 0.08;
const LISTEN_MIN_RATIO = 0.25;
const LISTEN_RANGE_RATIO = 0.75;
const LOOK_LISTEN = 0.7;
const LOOK_TRANSCRIBE = 0.9;
const LOOK_FORMAT = 0.8;
const HALF = 0.5;

function drawPillMascot(
  context: CanvasRenderingContext2D,
  theme: PillTheme,
  options: { look: number; elapsed: number },
): void {
  drawMascotOnCanvas(
    context,
    [PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY, PILL_DIMENSIONS.mascotScale],
    {
      theme,
      draw: { ...DEFAULT_MASCOT_OPTIONS, look: options.look, blink: computeBlink(options.elapsed) },
    },
  );
}

function drawListening(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  drawPillBackground(context, theme, { tintAlpha: 0, borderColor: null, shouldSkipBackground });
  drawPillMascot(context, theme, { look: LOOK_LISTEN, elapsed });
  for (let barIndex = 0; barIndex < BAR_COUNT; barIndex += 1) {
    const shape = PILL_BAR_SHAPE[barIndex] ?? HALF;
    const delayed = sampleMicLevel(elapsed - Math.abs(barIndex - 2) * BAR_DELAY_STEP);
    const barHeight =
      BASE_BAR_HEIGHT +
      MAX_BAR_SWING * clampUnit(shape * (LISTEN_MIN_RATIO + LISTEN_RANGE_RATIO * delayed));
    const centerX = PILL_DIMENSIONS.valueCenterX + (barIndex - 2) * BAR_GAP;
    drawVerticalBar(context, theme, {
      box: [centerX, PILL_DIMENSIONS.centerY, BAR_WIDTH, barHeight],
    });
  }
  drawPillLabel(context, theme, { text: labelText });
}

function drawDirtyBar(
  context: CanvasRenderingContext2D,
  theme: PillTheme,
  options: { barIndex: number; centerX: number; elapsed: number; shape: number },
): void {
  const baseClean = 6;
  const swingClean = 30;
  const jitterFreq = 10;
  const seedScale = 5.7;
  const dustCount = 3;
  const dustSpreadX = 12;
  const dustSpreadY = 34;
  const dirtyMin = 0.5;
  const dirtyAmp = 0.9;
  const barRadius = 3;
  const seedA = 3.3;
  const seedB = 1.7;

  const barHeight =
    (baseClean + swingClean * options.shape) *
    (dirtyMin +
      dirtyAmp *
        pseudoHash(options.barIndex * seedScale + Math.floor(options.elapsed * jitterFreq)));
  context.fillStyle = theme.dim;
  drawRoundedRect(
    context,
    [
      options.centerX - BAR_WIDTH / 2,
      PILL_DIMENSIONS.centerY - barHeight / 2,
      BAR_WIDTH,
      barHeight,
    ],
    barRadius,
  );
  context.fill();
  for (let dotIndex = 0; dotIndex < dustCount; dotIndex += 1) {
    context.beginPath();
    context.arc(
      options.centerX + (pseudoHash(options.barIndex + dotIndex * seedA) - HALF) * dustSpreadX,
      PILL_DIMENSIONS.centerY +
        (pseudoHash(options.barIndex * 2 + dotIndex * seedB) - HALF) * dustSpreadY,
      1,
      0,
      Math.PI * 2,
    );
    context.fill();
  }
}

function drawCleaningBars(
  context: CanvasRenderingContext2D,
  theme: PillTheme,
  options: { elapsed: number; isClean: boolean },
): void {
  const baseClean = 6;
  const swingClean = 30;
  for (let barIndex = 0; barIndex < BAR_COUNT; barIndex += 1) {
    const centerX = PILL_DIMENSIONS.valueCenterX + (barIndex - 2) * CLEAN_BAR_GAP;
    const shape = PILL_BAR_SHAPE[barIndex] ?? HALF;
    if (options.isClean) {
      drawVerticalBar(context, theme, {
        box: [centerX, PILL_DIMENSIONS.centerY, BAR_WIDTH, baseClean + swingClean * shape],
      });
    } else {
      drawDirtyBar(context, theme, { barIndex, centerX, elapsed: options.elapsed, shape });
    }
  }
}

function drawCleaning(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  const pad = 4;
  const wipeHideRatio = 0.88;
  const wipeAlpha = 0.9;
  const wipeTop = 6;
  const wipeBottom = 46;
  const wipeHeight = 40;
  drawPillBackground(context, theme, { tintAlpha: 0, borderColor: null, shouldSkipBackground });
  drawPillMascot(context, theme, { look: LOOK_LISTEN, elapsed });
  const progress = wrapModulo(elapsed, PILL_TIMING.cleaningLoop) / PILL_TIMING.cleaningLoop;
  const wipeX = lerpValue(
    PILL_DIMENSIONS.valueStartX - pad,
    PILL_DIMENSIONS.valueEndX + pad,
    easeInOutCubic(clampUnit(progress / PILL_TIMING.cleaningWipeRatio)),
  );
  context.save();
  context.beginPath();
  context.rect(wipeX, 0, PILL_DIMENSIONS.width, PILL_DIMENSIONS.height);
  context.clip();
  drawCleaningBars(context, theme, { elapsed, isClean: false });
  context.restore();

  context.save();
  context.beginPath();
  context.rect(0, 0, wipeX, PILL_DIMENSIONS.height);
  context.clip();
  drawCleaningBars(context, theme, { elapsed, isClean: true });
  context.restore();

  if (progress < wipeHideRatio) {
    const gradient = context.createLinearGradient(0, wipeTop, 0, wipeBottom);
    gradient.addColorStop(0, hexWithAlpha(theme.accentSpark, 0));
    gradient.addColorStop(HALF, hexWithAlpha(theme.accentSpark, wipeAlpha));
    gradient.addColorStop(1, hexWithAlpha(theme.accentSpark, 0));
    context.fillStyle = gradient;
    context.fillRect(wipeX - 1, wipeTop, 2, wipeHeight);
  }
  drawPillLabel(context, theme, { text: labelText });
}

function drawTranscribing(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  const itemCount = 6;
  const speed = 0.5;
  const startPad = 4;
  const endPad = 12;
  const morphStretch = 1.5;
  const chipBaseWidth = 15;
  const chipExtraWidth = 8;
  const chipHeight = 5;
  const barBaseHeight = 24;
  const barExtraHeight = 8;
  const fadeInEdge = 0.08;
  const fadeOutEdge = 0.1;
  const seedScale = 2.2;

  drawPillBackground(context, theme, { tintAlpha: 0, borderColor: null, shouldSkipBackground });
  drawMascotOnCanvas(
    context,
    [PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY, PILL_DIMENSIONS.mascotScale],
    {
      theme,
      draw: { ...DEFAULT_MASCOT_OPTIONS, look: LOOK_TRANSCRIBE, blink: computeBlink(elapsed) },
    },
  );
  const startX = PILL_DIMENSIONS.valueStartX + startPad;
  const endX = PILL_DIMENSIONS.valueEndX - endPad;
  for (let itemIndex = 0; itemIndex < itemCount; itemIndex += 1) {
    const progress = wrapModulo(elapsed * speed + itemIndex / itemCount, 1);
    const posX = lerpValue(startX, endX, progress);
    const morph = easeInOutCubic(clampUnit(progress * morphStretch));
    const width = lerpValue(
      chipHeight,
      chipBaseWidth + pseudoHash(itemIndex * seedScale) * chipExtraWidth,
      morph,
    );
    const height = lerpValue(
      barBaseHeight + pseudoHash(itemIndex) * barExtraHeight,
      chipHeight,
      morph,
    );
    context.globalAlpha =
      clampUnit(progress / fadeInEdge) * clampUnit((1 - progress) / fadeOutEdge);
    context.fillStyle = mixHex(theme.highlight, theme.accentPrimary, morph);
    drawRoundedRect(
      context,
      [posX - width / 2, PILL_DIMENSIONS.centerY - height / 2, width, height],
      Math.min(width, height) / 2,
    );
    context.fill();
  }
  context.globalAlpha = 1;
  drawPillLabel(context, theme, { text: labelText });
}

function drawFormatting(request: PillRenderRequest): void {
  const { context, elapsed, theme, labelText, shouldSkipBackground } = request;
  const pad = 3;
  const caretHide = 2.1;
  const caretTop = 5;
  const caretBottom = 47;
  const caretHeight = 42;
  const baseHalfH = 2.6;
  const popBoost = 0.18;
  const popDecay = 10;

  drawPillBackground(context, theme, { tintAlpha: 0, borderColor: null, shouldSkipBackground });
  drawMascotOnCanvas(
    context,
    [PILL_DIMENSIONS.mascotX, PILL_DIMENSIONS.mascotY, PILL_DIMENSIONS.mascotScale],
    { theme, draw: { ...DEFAULT_MASCOT_OPTIONS, look: LOOK_FORMAT, blink: computeBlink(elapsed) } },
  );
  const loopTime = wrapModulo(elapsed, PILL_TIMING.formattingLoop);
  const caretX = lerpValue(
    PILL_DIMENSIONS.valueStartX - pad,
    PILL_DIMENSIONS.valueEndX + pad,
    easeInOutCubic(clampUnit(loopTime / PILL_TIMING.formattingSweep)),
  );
  PILL_CHIP_ROWS.forEach(([rowY, widths]) => {
    let cursorX = PILL_DIMENSIONS.valueStartX;
    widths.forEach((chipWidth) => {
      const mid = cursorX + chipWidth / 2;
      const isPassed = caretX > mid;
      const pop = isPassed ? 1 + popBoost * clampUnit(1 - (caretX - mid) / popDecay) : 1;
      context.fillStyle = isPassed ? theme.accentPrimary : theme.faint;
      drawRoundedRect(
        context,
        [cursorX, rowY - baseHalfH * pop, chipWidth, baseHalfH * 2 * pop],
        baseHalfH * pop,
      );
      context.fill();
      cursorX += chipWidth + pad;
    });
  });

  if (loopTime < caretHide) {
    const gradient = context.createLinearGradient(0, caretTop, 0, caretBottom);
    gradient.addColorStop(0, hexWithAlpha(theme.highlight, 0));
    gradient.addColorStop(HALF, theme.highlight);
    gradient.addColorStop(1, hexWithAlpha(theme.highlight, 0));
    context.fillStyle = gradient;
    drawRoundedRect(context, [caretX - 1, caretTop, 2, caretHeight], 1);
    context.fill();
  }
  drawPillLabel(context, theme, { text: labelText });
}

export function drawPillState(request: PillRenderRequest): void {
  const state: PillState = request.state;
  switch (state) {
    case "listening":
    case "idle":
      drawListening(request);
      return;
    case "cleaning":
      drawCleaning(request);
      return;
    case "transcribing":
      drawTranscribing(request);
      return;
    case "formatting":
      drawFormatting(request);
      return;
    case "done":
      drawDone(request);
      return;
    case "error":
      drawError(request);
      return;
    case "no-speech":
      drawNoSpeech(request);
      return;
    case "loading":
      drawLoading(request);
      return;
  }
}
