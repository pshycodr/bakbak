import type { PillTheme } from "@/types/pillMotion";

export const PILL_DIMENSIONS = {
  width: 232,
  height: 52,
  radius: 25.5,
  valueStartX: 50,
  valueEndX: 128,
  valueCenterX: 89,
  centerY: 26,
  mascotX: 26,
  mascotY: 26,
  mascotScale: 13,
  labelX: 214,
  transitionDuration: 0.4,
  slideDistance: 31.2,
} as const;

export const PILL_BAR_SHAPE = [0.38, 0.66, 1, 0.7, 0.42] as const;

export const PILL_CHIP_ROWS: Array<[number, number[]]> = [
  [16, [12, 20, 8, 15, 9]],
  [32, [16, 9, 22, 11]],
];

export const PILL_TIMING = {
  blinkPeriod: 3.4,
  blinkDuration: 0.14,
  sparkAngleOne: 0.45,
  sparkAngleTwo: 1.05,
  cleaningLoop: 2.2,
  cleaningWipeRatio: 0.8,
  transcribingLoop: 2,
  formattingLoop: 2.6,
  formattingSweep: 1.9,
  doneDuration: 2,
  noSpeechDuration: 0.7,
  loadingLoop: 3.2,
  loadingFill: 2.6,
} as const;

export const PILL_THEMES: Record<"dark" | "light", PillTheme> = {
  dark: {
    bg: "#06162A",
    border: "rgba(80,239,167,0.30)",
    fg: "#FAF7EC",
    dim: "rgba(250,247,236,0.5)",
    faint: "rgba(250,247,236,0.14)",
    accentPrimary: "#50EFA7",
    accentSecondary: "#7BF9B5",
    accentSpark: "#8AF857",
    highlight: "#D7FCD9",
    shade: "#3ACC74",
    error: "#FF6B6B",
    ink: "#06162A",
    body: "#FAF7EC",
    bodyStroke: null,
  },
  light: {
    bg: "#FAF7EC",
    border: "rgba(6,22,42,0.18)",
    fg: "#06162A",
    dim: "rgba(6,22,42,0.5)",
    faint: "rgba(6,22,42,0.10)",
    accentPrimary: "#2A9B58",
    accentSecondary: "#3ACC74",
    accentSpark: "#4FA82A",
    highlight: "#42D784",
    shade: "#1F8A4C",
    error: "#E5484D",
    ink: "#06162A",
    body: "#FFFFFF",
    bodyStroke: "rgba(6,22,42,0.2)",
  },
};
