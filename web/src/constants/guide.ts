import type { GuideStop } from "@/types";

export const GUIDE_THRESHOLDS = [0.15, 0.4, 0.7];

export const MASCOT_GUIDE_STOPS: GuideStop[] = [
  {
    sectionId: "top",
    mood: "done",
    eyebrow: "Welcome",
    message: "Pick any language below to watch BakBak type it offline.",
  },
  {
    sectionId: "routing",
    mood: "listening",
    eyebrow: "Multilingual",
    message: "Mix English, Hindi, or Bengali in one sentence without switching modes.",
  },
  {
    sectionId: "how-it-works",
    mood: "thinking",
    eyebrow: "One shortcut",
    message: "Hold Ctrl + Alt + Space, speak naturally, and let go to paste.",
  },
  {
    sectionId: "languages",
    mood: "listening",
    eyebrow: "11 languages",
    message: "English, Hindi, Bengali, and eight more Indian languages ready out of the box.",
  },
  {
    sectionId: "offline",
    mood: "done",
    eyebrow: "Private",
    message: "Everything stays on your laptop. No cloud, no account, no uploads.",
  },
  {
    sectionId: "features",
    mood: "idle",
    eyebrow: "Preferences",
    message: "Tune your shortcut, pill placement, noise filter, and tone in Settings.",
  },
  {
    sectionId: "places",
    mood: "listening",
    eyebrow: "Any window",
    message: "Works wherever your cursor blinks: chat, editor, email, or notes.",
  },
  {
    sectionId: "install",
    mood: "done",
    eyebrow: "Linux 1.1.0",
    message: "Grab the package for your distro and start dictating in minutes.",
  },
  {
    sectionId: "faq",
    mood: "thinking",
    eyebrow: "Questions",
    message: "Straight answers on privacy, Wayland support, and shortcuts.",
  },
];
