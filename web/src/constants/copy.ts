import type { SectionHeadings } from "@/types";

export const SECTION_HEADINGS: SectionHeadings = {
  howItWorks: {
    eyebrow: "How it works",
    title: "Hold, speak, release. It's typed.",
    description:
      "One shortcut starts BakBak wherever you are typing. The floating pill shows your progress without ever taking focus from your window.",
  },
  languages: {
    eyebrow: "Languages",
    title: "English, Hindi, Bengali, and the words in between.",
    description:
      "Speak in English, Hindi, Bengali, or mix them mid-sentence. BakBak keeps code-mixed speech together instead of splitting it apart.",
  },
  offline: {
    eyebrow: "Privacy",
    title: "Your voice stays yours.",
    description:
      "Everything happens right on your computer. Your voice, your transcripts, and your formatting never leave your machine.",
  },
  features: {
    eyebrow: "Preferences",
    title: "Everything you need, one window away.",
    description:
      "A non-focus-stealing pill, eleven languages, background noise reduction, automatic punctuation, custom shortcuts, and a quiet tray icon.",
  },
  places: {
    eyebrow: "Where it lands",
    title: "Say it wherever the cursor is.",
    description:
      "BakBak pastes into any text field that accepts Ctrl+V, from team chat to git commit. Here are six places people reach for their voice first.",
  },
  install: {
    eyebrow: "Install",
    title: "Up and dictating on Linux in a few minutes.",
    description:
      "Version 1.0.0 ships as Arch AUR packages, .deb, .rpm, AppImage and a tarball for Linux x86_64.",
  },
  platform: {
    eyebrow: "Linux desktop notes",
    title: "Works across X11 and Wayland, with honest caveats.",
    description:
      "The global shortcut works across display servers. Clipboard and auto-paste helpers depend on your session; the table shows what the project documents.",
  },
  faq: {
    eyebrow: "FAQ",
    title: "Good questions.",
    description:
      "Privacy, language support, shortcuts, Wayland behaviour, and what is coming next.",
  },
};

export const CTA_COPY = {
  eyebrow: "Ready when you are",
  title: "Stop typing what you can say.",
  description:
    "Download BakBak 1.0.0 for Linux x86_64, pick your languages, then hold Ctrl + Alt + Space in any text field.",
  primaryLabel: "Download BakBak 1.0.0",
  secondaryLabel: "View source on GitHub",
} as const;
