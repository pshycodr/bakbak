import { PILL_TIMING } from "@/constants/pillMotion";

const HALF = 0.5;
const FOUR = 4;
const CUBIC_POWER = 3;
const BACK_OVERSHOOT = 1.70158;
const HEX_RADIX = 16;
const BYTE_MASK = 255;
const RED_SHIFT = 16;
const GREEN_SHIFT = 8;
const HASH_A = 127.1;
const HASH_B = 311.7;
const HASH_SCALE = 43758.5453;
const MIC_BASE = 0.1;
const MIC_RANGE = 0.9;
const MIC_ENV_BASE = 0.55;
const MIC_ENV_AMP = 0.45;
const MIC_ENV_FREQ_A = 1.3;
const MIC_ENV_FREQ_B = 0.47;
const MIC_ENV_PHASE = 1.2;
const MIC_SYL_FREQ_A = 4.7;
const MIC_SYL_FREQ_B = 7.9;

export function clampUnit(value: number): number {
  return Math.min(1, Math.max(0, value));
}

export function lerpValue(start: number, end: number, progress: number): number {
  return start + (end - start) * progress;
}

export function wrapModulo(value: number, period: number): number {
  return ((value % period) + period) % period;
}

export function easeOutCubic(progress: number): number {
  return 1 - (1 - progress) ** CUBIC_POWER;
}

export function easeInOutCubic(progress: number): number {
  if (progress < HALF) {
    return FOUR * progress ** CUBIC_POWER;
  }
  const negTwo = -2;
  const shifted = negTwo * progress + 2;
  return 1 - shifted ** CUBIC_POWER / 2;
}

export function easeOutBack(progress: number): number {
  const c3 = BACK_OVERSHOOT + 1;
  return 1 + c3 * (progress - 1) ** CUBIC_POWER + BACK_OVERSHOOT * (progress - 1) ** 2;
}

export function pseudoHash(seed: number): number {
  const raw = Math.sin(seed * HASH_A + HASH_B) * HASH_SCALE;
  return raw - Math.floor(raw);
}

export function hexWithAlpha(hex: string, alpha: number): string {
  const parsed = Number.parseInt(hex.slice(1), HEX_RADIX);
  const red = (parsed >> RED_SHIFT) & BYTE_MASK;
  const green = (parsed >> GREEN_SHIFT) & BYTE_MASK;
  const blue = parsed & BYTE_MASK;
  return `rgba(${red},${green},${blue},${alpha})`;
}

export function mixHex(hexA: string, hexB: string, progress: number): string {
  const colorA = Number.parseInt(hexA.slice(1), HEX_RADIX);
  const colorB = Number.parseInt(hexB.slice(1), HEX_RADIX);
  const red = Math.trunc(
    lerpValue((colorA >> RED_SHIFT) & BYTE_MASK, (colorB >> RED_SHIFT) & BYTE_MASK, progress),
  );
  const green = Math.trunc(
    lerpValue((colorA >> GREEN_SHIFT) & BYTE_MASK, (colorB >> GREEN_SHIFT) & BYTE_MASK, progress),
  );
  const blue = Math.trunc(lerpValue(colorA & BYTE_MASK, colorB & BYTE_MASK, progress));
  return `rgb(${red},${green},${blue})`;
}

export function sampleMicLevel(elapsed: number): number {
  const envelope =
    MIC_ENV_BASE +
    MIC_ENV_AMP *
      Math.sin(elapsed * MIC_ENV_FREQ_A) *
      Math.sin(elapsed * MIC_ENV_FREQ_B + MIC_ENV_PHASE);
  const syllable =
    MIC_ENV_BASE * Math.abs(Math.sin(elapsed * MIC_SYL_FREQ_A)) +
    MIC_ENV_AMP * Math.abs(Math.sin(elapsed * MIC_SYL_FREQ_B + 1));
  return clampUnit(MIC_BASE + envelope * MIC_RANGE * syllable);
}

export function computeBlink(elapsed: number): number {
  const phase = wrapModulo(elapsed, PILL_TIMING.blinkPeriod);
  if (phase < PILL_TIMING.blinkDuration) {
    return Math.sin((phase / PILL_TIMING.blinkDuration) * Math.PI);
  }
  return 0;
}
