export const SMOOTH_EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

export const WORDMARK_TRANSITION = {
  duration: 0.65,
  ease: SMOOTH_EASE,
} as const;

export const WINDOW_TRANSITION = {
  duration: 0.55,
  ease: SMOOTH_EASE,
} as const;

export const PILL_SPRING = {
  type: "spring",
  stiffness: 180,
  damping: 26,
  mass: 1,
} as const;

export const WORDMARK_VARIANTS = {
  initial: { opacity: 0, x: 28, filter: "blur(8px)" },
  animate: { opacity: 1, x: 0, filter: "blur(0px)" },
  exit: { opacity: 0, x: -28, filter: "blur(8px)" },
} as const;

export const WINDOW_VARIANTS = {
  initial: { opacity: 0, y: 12, scale: 0.992 },
  animate: { opacity: 1, y: 0, scale: 1 },
  exit: { opacity: 0, y: -10, scale: 0.995 },
} as const;

export const GUIDE_TEXT_VARIANTS = {
  initial: { opacity: 0, y: 6 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -6 },
} as const;
