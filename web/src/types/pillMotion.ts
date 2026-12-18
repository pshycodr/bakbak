import type { PillState } from "@/types/demo";

export type MascotEyeMode = "open" | "happy" | "sad";

export interface PillTheme {
  bg: string;
  border: string;
  fg: string;
  dim: string;
  faint: string;
  accentPrimary: string;
  accentSecondary: string;
  accentSpark: string;
  highlight: string;
  shade: string;
  error: string;
  ink: string;
  body: string;
  bodyStroke: string | null;
}

export interface MascotDrawOptions {
  eyeMode: MascotEyeMode;
  look: number;
  blink: number;
  scaleX: number;
  scaleY: number;
  rotation: number;
  glow: number;
}

export interface PillBackgroundOptions {
  tintAlpha: number;
  borderColor: string | null;
  shouldSkipBackground: boolean;
}

export interface PillRenderRequest {
  context: CanvasRenderingContext2D;
  state: PillState;
  elapsed: number;
  theme: PillTheme;
  labelText: string;
  shouldSkipBackground: boolean;
}

export interface UsePillCanvasOptions {
  state: PillState;
  pillLabel: string;
  scale: number;
  isShown: boolean;
  isReduced: boolean;
}

export interface TransitionTracker {
  currentState: PillState;
  previousState: PillState | null;
  stateStartedAt: number;
  previousStartedAt: number;
}
