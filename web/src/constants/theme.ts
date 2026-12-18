import type { SectionTone } from "@/types";

export const TONE_CLASS: Record<SectionTone, string> = {
  cream: "bg-cream text-ink",
  white: "bg-white text-ink",
  sand: "bg-sand text-ink",
  ink: "bg-ink text-cream",
  green: "bg-green text-ink",
};

export const IS_TONE_DARK: Record<SectionTone, boolean> = {
  cream: false,
  white: false,
  sand: false,
  ink: true,
  green: false,
};
