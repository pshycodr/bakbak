import { PILL_DIMENSIONS } from "@/constants/pillMotion";
import type { MascotDrawOptions, MascotEyeMode, PillBackgroundOptions, PillTheme } from "@/types";
import { clampUnit, hexWithAlpha, lerpValue } from "@/utils/pillMath";

const FULL_TURN = Math.PI * 2;
const HALF = 0.5;
const MIN_SPARK_LEN = 0.3;
const SPARK_WIDTH_RATIO = 0.2;
const SPARK_LINE_WIDTH = 1.4;

export const DEFAULT_MASCOT_OPTIONS: MascotDrawOptions = {
  eyeMode: "open",
  look: 0,
  blink: 0,
  scaleX: 1,
  scaleY: 1,
  rotation: 0,
  glow: 0,
};

export function drawRoundedRect(
  context: CanvasRenderingContext2D,
  bounds: [number, number, number, number],
  radiusInput: number,
): void {
  const [left, top, width, height] = bounds;
  const radius = Math.max(0, Math.min(radiusInput, width / 2, height / 2));
  context.beginPath();
  context.moveTo(left + radius, top);
  context.arcTo(left + width, top, left + width, top + height, radius);
  context.arcTo(left + width, top + height, left, top + height, radius);
  context.arcTo(left, top + height, left, top, radius);
  context.arcTo(left, top, left + width, top, radius);
  context.closePath();
}

export function drawPillBackground(
  context: CanvasRenderingContext2D,
  theme: PillTheme,
  options: PillBackgroundOptions,
): void {
  const bounds: [number, number, number, number] = [
    HALF,
    HALF,
    PILL_DIMENSIONS.width - 1,
    PILL_DIMENSIONS.height - 1,
  ];
  if (!options.shouldSkipBackground) {
    drawRoundedRect(context, bounds, PILL_DIMENSIONS.radius);
    context.fillStyle = theme.bg;
    context.fill();
  }
  if (options.tintAlpha > 0) {
    drawRoundedRect(context, bounds, PILL_DIMENSIONS.radius);
    context.fillStyle = hexWithAlpha(theme.error, options.tintAlpha);
    context.fill();
  }
  if (!options.shouldSkipBackground || options.borderColor !== null) {
    drawRoundedRect(context, bounds, PILL_DIMENSIONS.radius);
    context.lineWidth = 1;
    context.strokeStyle = options.borderColor ?? theme.border;
    context.stroke();
  }
}

export function drawPillLabel(
  context: CanvasRenderingContext2D,
  theme: PillTheme,
  options: { text: string; alpha?: number },
): void {
  context.save();
  context.font = '600 12px Figtree, system-ui, -apple-system, "Segoe UI", sans-serif';
  context.textAlign = "right";
  context.textBaseline = "middle";
  context.globalAlpha = options.alpha ?? 1;
  context.fillStyle = theme.fg;
  context.fillText(options.text, PILL_DIMENSIONS.labelX, PILL_DIMENSIONS.centerY + HALF);
  context.restore();
}

export function drawVerticalBar(
  context: CanvasRenderingContext2D,
  theme: PillTheme,
  options: { box: [number, number, number, number]; alpha?: number },
): void {
  const [centerX, centerY, width, rawHeight] = options.box;
  const height = Math.max(rawHeight, width);
  const gradient = context.createLinearGradient(0, centerY - height / 2, 0, centerY + height / 2);
  gradient.addColorStop(0, theme.highlight);
  gradient.addColorStop(1, theme.accentPrimary);
  context.save();
  context.globalAlpha = options.alpha ?? 1;
  context.fillStyle = gradient;
  drawRoundedRect(context, [centerX - width / 2, centerY - height / 2, width, height], width / 2);
  context.fill();
  context.restore();
}

export function drawSpark(
  context: CanvasRenderingContext2D,
  pose: [number, number, number, number],
  options: { color: string; alpha?: number },
): void {
  const [posX, posY, length, angle] = pose;
  const alpha = options.alpha ?? 1;
  if (length <= MIN_SPARK_LEN || alpha <= 0) {
    return;
  }
  context.save();
  context.translate(posX, posY);
  context.rotate(angle);
  context.globalAlpha = clampUnit(alpha);
  context.fillStyle = options.color;
  context.strokeStyle = options.color;
  context.lineJoin = "round";
  context.lineWidth = SPARK_LINE_WIDTH;
  const halfWidth = length * SPARK_WIDTH_RATIO;
  context.beginPath();
  context.moveTo(0, length / 2);
  context.lineTo(-halfWidth, -length / 2);
  context.lineTo(halfWidth, -length / 2);
  context.closePath();
  context.fill();
  context.stroke();
  context.restore();
}

function drawSingleEye(
  context: CanvasRenderingContext2D,
  eyeMode: MascotEyeMode,
  options: { eyeNumber: number; blink: number },
): void {
  const eyeTilt = -0.12;
  const eyeWidth = 0.17;
  const eyeHeight = 0.44;
  const eyeRadius = 0.085;
  const minScale = 0.05;
  const happyX = 0.12;
  const happyY = 0.07;
  const happyCurveY = -0.17;
  const sadAngle = 0.4;
  const sadHeight = 0.32;

  if (eyeMode === "open") {
    const openScale = Math.max(minScale, 1 - options.blink);
    context.rotate(eyeTilt);
    drawRoundedRect(
      context,
      [-eyeWidth / 2, (-eyeHeight / 2) * openScale, eyeWidth, eyeHeight * openScale],
      eyeRadius,
    );
    context.fill();
    return;
  }
  if (eyeMode === "happy") {
    context.beginPath();
    context.moveTo(-happyX, happyY);
    context.quadraticCurveTo(0, happyCurveY, happyX, happyY);
    context.stroke();
    return;
  }
  context.rotate(options.eyeNumber === 0 ? -sadAngle : sadAngle);
  drawRoundedRect(context, [-eyeWidth / 2, -sadHeight / 2, eyeWidth, sadHeight], eyeRadius);
  context.fill();
}

function drawEyes(
  context: CanvasRenderingContext2D,
  theme: PillTheme,
  options: { eyeMode: MascotEyeMode; look: number; blink: number },
): void {
  const leftX = -0.14;
  const leftY = 0.02;
  const rightX = 0.38;
  const rightY = -0.1;
  const lookShift = 0.12;
  const eyeLineWidth = 0.12;
  const eyePositions: Array<[number, number]> = [
    [leftX + options.look * lookShift, leftY],
    [rightX + options.look * lookShift, rightY],
  ];
  context.fillStyle = theme.ink;
  context.strokeStyle = theme.ink;
  context.lineCap = "round";
  context.lineWidth = eyeLineWidth;

  eyePositions.forEach(([posX, posY], eyeNumber) => {
    context.save();
    context.translate(posX, posY);
    drawSingleEye(context, options.eyeMode, { eyeNumber, blink: options.blink });
    context.restore();
  });
}

function drawMascotShell(context: CanvasRenderingContext2D, theme: PillTheme, glow: number): void {
  const glowInner = 0.7;
  const glowAlpha = 0.32;
  const gradStopMid = 0.55;
  const outerOffsetX = -0.06;
  const outerOffsetY = 0.1;
  const outerRadius = 0.95;
  const innerOffsetX = 0.06;
  const innerOffsetY = -0.04;
  const innerRadius = 0.88;
  const bodyStrokeWidth = 0.05;
  const tailStartX = -0.62;
  const tailStartY = 0.7;
  const tailCp1X = -0.78;
  const tailCp1Y = 1.05;
  const tailTipX = -0.72;
  const tailTipY = 1.2;
  const tailCp2X = -0.4;
  const tailCp2Y = 1.05;
  const tailEndX = -0.1;
  const tailEndY = 0.92;
  const gradBounds = 0.9;
  const gradBottom = 0.95;

  if (glow > 0) {
    const glowGrad = context.createRadialGradient(0, 0, glowInner, 0, 0, 2);
    glowGrad.addColorStop(0, hexWithAlpha(theme.accentPrimary, glowAlpha * glow));
    glowGrad.addColorStop(1, hexWithAlpha(theme.accentPrimary, 0));
    context.fillStyle = glowGrad;
    context.beginPath();
    context.arc(0, 0, 2, 0, FULL_TURN);
    context.fill();
  }

  const shellGrad = context.createLinearGradient(-gradBounds, gradBounds, glowInner, gradBottom);
  shellGrad.addColorStop(0, theme.shade);
  shellGrad.addColorStop(gradStopMid, theme.accentSecondary);
  shellGrad.addColorStop(1, theme.highlight);
  context.fillStyle = shellGrad;
  context.beginPath();
  context.arc(outerOffsetX, outerOffsetY, outerRadius, 0, FULL_TURN);
  context.fill();

  context.beginPath();
  context.moveTo(tailStartX, tailStartY);
  context.quadraticCurveTo(tailCp1X, tailCp1Y, tailTipX, tailTipY);
  context.quadraticCurveTo(tailCp2X, tailCp2Y, tailEndX, tailEndY);
  context.closePath();
  context.fillStyle = theme.accentSecondary;
  context.fill();

  context.beginPath();
  context.arc(innerOffsetX, innerOffsetY, innerRadius, 0, FULL_TURN);
  context.fillStyle = theme.body;
  context.fill();
  if (theme.bodyStroke !== null) {
    context.lineWidth = bodyStrokeWidth;
    context.strokeStyle = theme.bodyStroke;
    context.stroke();
  }
}

export function drawMascotOnCanvas(
  context: CanvasRenderingContext2D,
  placement: [number, number, number],
  options: { theme: PillTheme; draw: MascotDrawOptions },
): void {
  const [centerX, centerY, scale] = placement;
  context.save();
  context.translate(centerX, centerY);
  context.rotate(options.draw.rotation);
  context.scale(scale * options.draw.scaleX, scale * options.draw.scaleY);
  drawMascotShell(context, options.theme, options.draw.glow);
  drawEyes(context, options.theme, {
    eyeMode: options.draw.eyeMode,
    look: options.draw.look,
    blink: options.draw.blink,
  });
  context.restore();
}

function measureSegments(points: Array<[number, number]>): {
  segments: number[];
  totalLength: number;
} {
  const segments: number[] = [];
  let totalLength = 0;
  for (let index = 1; index < points.length; index += 1) {
    const prev = points[index - 1];
    const curr = points[index];
    if (prev && curr) {
      const length = Math.hypot(curr[0] - prev[0], curr[1] - prev[1]);
      segments.push(length);
      totalLength += length;
    }
  }
  return { segments, totalLength };
}

export function drawPartialPolyline(
  context: CanvasRenderingContext2D,
  points: Array<[number, number]>,
  progress: number,
): void {
  const first = points[0];
  if (!first) {
    return;
  }
  const { segments, totalLength } = measureSegments(points);
  let remaining = clampUnit(progress) * totalLength;
  context.beginPath();
  context.moveTo(first[0], first[1]);
  for (let index = 1; index < points.length && remaining > 0; index += 1) {
    const prev = points[index - 1];
    const curr = points[index];
    const segmentLength = segments[index - 1] ?? 0;
    if (prev && curr && segmentLength > 0) {
      const ratio = Math.min(1, remaining / segmentLength);
      context.lineTo(lerpValue(prev[0], curr[0], ratio), lerpValue(prev[1], curr[1], ratio));
      remaining -= segmentLength;
    }
  }
  context.stroke();
}
