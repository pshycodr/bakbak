import {
  AudioLines,
  FileText,
  Globe2,
  Keyboard,
  Mail,
  MessageCircle,
  Search,
  Settings2,
  ShieldCheck,
  Sparkles,
  SquareTerminal,
  TextCursorInput,
  WandSparkles,
} from "lucide-react";

import type {
  FactItem,
  FeatureItem,
  PillStateOption,
  RouteCardData,
  StepItem,
  UseCaseItem,
} from "@/types";

export const HOW_IT_WORKS_STEPS: StepItem[] = [
  {
    id: "hold",
    number: "01",
    title: "Hold the shortcut",
    description:
      "Press and hold Ctrl, Alt and Space, or whatever shortcut you set in General. A floating pill appears without taking focus from your window.",
  },
  {
    id: "speak",
    number: "02",
    title: "Speak naturally",
    description:
      "Live audio bars and a typewriter transcript follow your voice while the key stays down. Speak English, Hindi, Bengali or mix them.",
  },
  {
    id: "clean",
    number: "03",
    title: "Clean the audio",
    description:
      "BakBak reduces background noise like keyboard clatter and room hum automatically before turning your speech into text.",
  },
  {
    id: "transcribe",
    number: "04",
    title: "Understand your language",
    description:
      "BakBak recognizes the language you are speaking, or switches mid-sentence, right on your own computer.",
  },
  {
    id: "paste",
    number: "05",
    title: "Format and paste",
    description:
      "English is automatically punctuated and structured, then pasted with Ctrl+V right where your cursor is blinking.",
  },
];

export const FEATURE_ITEMS: FeatureItem[] = [
  {
    id: "pill",
    title: "Push-to-talk pill",
    description:
      "A non-focus-stealing overlay with live audio bars, a typewriter transcript and a clear state for every step.",
    icon: AudioLines,
  },
  {
    id: "multilingual",
    title: "Eleven languages + mixed",
    description:
      "Dictate in English, Hindi, Bengali, or eight other Indian languages, or mix English with Hindi or Bengali.",
    icon: Globe2,
  },
  {
    id: "cleanup",
    title: "Noise reduction",
    description:
      "Optional background noise reduction keeps keyboard clatter and room hum out of your dictation.",
    icon: Sparkles,
  },
  {
    id: "formatting",
    title: "Clean formatting",
    description:
      "Automatic punctuation, capitalization, and casual-to-formal tone presets for English dictation.",
    icon: WandSparkles,
  },
  {
    id: "shortcut",
    title: "Custom shortcuts",
    description:
      "Keep Ctrl + Alt + Space or bind any push-to-talk key combination that fits your Linux workflow.",
    icon: Keyboard,
  },
  {
    id: "settings",
    title: "Settings and tray",
    description:
      "Hotkeys, microphone, languages, appearance and autostart live in one clean window, with a tray icon close by.",
    icon: Settings2,
  },
  {
    id: "cli",
    title: "CLI transcription",
    description:
      "Transcribe an audio file directly with bakbak path/to/audio.wav and an optional language code.",
    icon: SquareTerminal,
  },
  {
    id: "offline",
    title: "100% offline",
    description:
      "No account, no cloud, no telemetry. Your voice and transcripts stay on your machine.",
    icon: ShieldCheck,
  },
];

export const USE_CASE_ITEMS: UseCaseItem[] = [
  {
    id: "chat",
    title: "Team chat",
    description:
      "Answer a thread without leaving the conversation or breaking your train of thought.",
    example: "कल सुबह की meeting ग्यारह बजे रख लेते हैं।",
    icon: MessageCircle,
    sampleId: "mixed",
  },
  {
    id: "docs",
    title: "Docs and notes",
    description:
      "Dictate a paragraph in plain words, and BakBak tidies punctuation and casing before it lands.",
    example: "Move the design review to tomorrow at ten.",
    icon: FileText,
    sampleId: "english",
  },
  {
    id: "email",
    title: "Email and replies",
    description:
      "Write the longer reply at the speed you speak, in the language you would say it in.",
    example: "नमस्ते, कल की बैठक दस बजे तक स्थगित कर दी गई है।",
    icon: Mail,
    sampleId: "hindi",
  },
  {
    id: "terminal",
    title: "Commit messages",
    description:
      "Describe the change out loud and paste it straight into git commit, in English or Bengali.",
    example: 'git commit -m "মডেল লোড হওয়ার বার্তা ঠিক করা হলো"',
    icon: SquareTerminal,
    sampleId: "bengali",
  },
  {
    id: "prompts",
    title: "Prompts and search",
    description:
      "Speak the long prompt or query you would rather not type, in whichever language fits.",
    example: "summarize the release checklist for Friday morning",
    icon: Search,
    sampleId: "english",
  },
  {
    id: "anywhere",
    title: "Any text field",
    description: "If you can click into it and press Ctrl+V, BakBak can put your words there.",
    example: "বাংলায় লিখতে এখন আর কীবোর্ডে হাত দিতে হয় না।",
    icon: TextCursorInput,
    sampleId: "bengali",
  },
];

export const FACT_ITEMS: FactItem[] = [
  {
    id: "offline",
    value: "100% Offline",
    label: "Your voice, cleanup and transcripts stay on your laptop",
  },
  {
    id: "languages",
    value: "11 languages",
    label: "English, Hindi, Bengali, plus eight more Indian languages",
  },
  { id: "account", value: "No account", label: "No sign-up, no subscription, no cloud uploads" },
  {
    id: "release",
    value: "Linux 1.1.0",
    label: "Built for Arch, Hyprland, Wayland and X11 under GPL-3.0",
  },
];

export const PILL_STATE_OPTIONS: PillStateOption[] = [
  {
    id: "listening",
    label: "Listening",
    description:
      "BakBak listens only while the shortcut is held. Live bars and a typewriter transcript follow your voice, and the pill never takes focus.",
  },
  {
    id: "cleaning",
    label: "Cleaning",
    description:
      "Optional noise reduction softens keyboard clatter and room hum before your speech is turned into text.",
  },
  {
    id: "transcribing",
    label: "Transcribing",
    description:
      "BakBak recognizes the spoken language, English, Hindi, Bengali, or mixed speech, right on your own computer.",
  },
  {
    id: "formatting",
    label: "Formatting",
    description:
      "For English, BakBak adds punctuation, structure and a tone from casual to formal. Indian languages are typed naturally.",
  },
  {
    id: "done",
    label: "Done",
    description:
      "The finished text is pasted into the window that had focus with Ctrl+V, or left on the clipboard when auto-paste is not available.",
  },
  {
    id: "no-speech",
    label: "No speech",
    description:
      "Nothing usable was heard, so BakBak goes back to idle without pasting anything. Hold the shortcut while you speak.",
  },
];

export const ROUTE_CARDS: RouteCardData[] = [
  {
    id: "english",
    language: "English",
    scriptClass: "script-latin",
    model: "Clean punctuation & tone",
    size: "Auto-formatted",
    detail:
      "Speak at your natural pace. BakBak cleans up pauses, fixes capitalization, and adds punctuation before pasting.",
    isPrimary: true,
  },
  {
    id: "indian",
    language: "हिन्दी · বাংলা · தமிழ் · తెలుగు + 7 more",
    scriptClass: "script-devanagari",
    model: "Mother-tongue dictation",
    size: "11 languages",
    detail:
      "Switch effortlessly between Hindi, Bengali, and eight other Indian languages, or mix English words into the same sentence.",
    isPrimary: true,
  },
  {
    id: "mixed",
    language: "Code-mixed speech",
    scriptClass: "script-latin",
    model: "One natural sentence",
    size: "No mode switching",
    detail:
      "Say “कल सुबह की meeting ग्यारह बजे रख लेते हैं” without toggling a single setting. BakBak keeps mixed speech together.",
    isPrimary: false,
  },
];

export const OFFLINE_POINTS: Array<{ id: string; title: string; description: string }> = [
  {
    id: "record",
    title: "Only listens when held",
    description:
      "Your microphone is active only while you hold the push-to-talk shortcut, and stops the instant you let go.",
  },
  {
    id: "cleanup",
    title: "Private by default",
    description:
      "Your voice and transcripts never leave your computer. Nothing is uploaded, logged, or stored on external servers.",
  },
  {
    id: "offline-anywhere",
    title: "Works anywhere, even offline",
    description:
      "Dictate on a flight, on a train, or in an air-gapped workspace, no internet connection needed.",
  },
  {
    id: "open-source",
    title: "Open source under GPL-3.0",
    description:
      "Inspect the code, build it yourself, or install a native Linux package with no account or lock-in.",
  },
];

export const PIPELINE_NODES: Array<{ id: string; label: string; detail: string }> = [
  { id: "audio", label: "Hold", detail: "Shortcut" },
  { id: "clean", label: "Clean", detail: "Noise filter" },
  { id: "detect", label: "Listen", detail: "11 languages" },
  { id: "format", label: "Polish", detail: "Punctuation" },
  { id: "paste", label: "Paste", detail: "Ctrl+V" },
];

export const MIXED_SPEECH_NOTES: string[] = [
  "English, Hindi, and Bengali are enabled out of the box.",
  "Spoken sentences can switch between Hindi, Bengali and English words.",
  "English dictation can be automatically punctuated or kept raw in Settings.",
];
