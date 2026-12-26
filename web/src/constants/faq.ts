import type { FaqItem } from "@/types";

export const FAQ_ITEMS: FaqItem[] = [
  {
    id: "privacy",
    question: "Does BakBak send my audio or transcripts anywhere?",
    answer:
      "No. Everything happens on your own computer. Your voice, your transcripts, and your formatting never leave your laptop, and there is no account or cloud connection required to dictate.",
  },
  {
    id: "languages",
    question: "Which languages can I dictate in?",
    answer:
      "English, Hindi and Bengali are enabled by default. The language selector lists eleven languages: English, Hindi, Bengali, Assamese, Gujarati, Kannada, Malayalam, Marathi, Punjabi, Tamil and Telugu. You can also mix English with Hindi or Bengali in the same sentence.",
  },
  {
    id: "requirements",
    question: "What does my computer need?",
    answer:
      "A Linux x86_64 machine with a microphone. BakBak runs smoothly on standard laptops with no dedicated graphics card required.",
  },
  {
    id: "getting-started",
    question: "How do I start dictating after installing?",
    answer:
      "Install BakBak for your Linux distribution, add your user to the input group so the global shortcut works everywhere, open Settings to pick your languages, and hold Ctrl + Alt + Space in any app.",
  },
  {
    id: "wayland",
    question: "Does the shortcut and auto-paste work on Wayland?",
    answer:
      "The global shortcut works across both Wayland and X11. Copy and auto-paste depend on your desktop session: Hyprland uses wl-copy and wtype, GNOME and KDE Wayland use ydotool when running or leave text on your clipboard for Ctrl+V, and X11 uses xclip or xsel with xdotool.",
  },
  {
    id: "hotkey",
    question: "Can I change the shortcut, and why does it need the input group?",
    answer:
      "Yes. The default dictation shortcut is Ctrl + Alt + Space and the settings shortcut is Ctrl + Alt + S, and both can be changed in General. Linux requires your user to belong to the input group so BakBak can listen for the shortcut globally.",
  },
  {
    id: "formatting",
    question: "Does BakBak clean up punctuation automatically?",
    answer:
      "Yes. English dictation is automatically punctuated, capitalized, and structured before pasting, and you can toggle that on or off in Settings. Hindi, Bengali, and mixed speech are typed naturally as you speak.",
  },
  {
    id: "other-os",
    question: "Can I use BakBak on Windows or macOS?",
    answer:
      "Not yet. BakBak 1.1.0 is built for Linux x86_64 first, with Windows and macOS support planned for the future.",
  },
  {
    id: "cli",
    question: "Can I transcribe an audio file from the terminal?",
    answer:
      "Yes. Run bakbak path/to/audio.wav with an optional language code. You can also run bakbak --version, bakbak --self-test, and bakbak --settings.",
  },
];
