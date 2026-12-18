import type { InstallMethod, OsId, TextPair } from "@/types";

export const MASCOT_BAR_SPECS: Array<{ x: number; maxHeight: number }> = [
  { x: 668, maxHeight: 95 },
  { x: 742, maxHeight: 190 },
  { x: 814, maxHeight: 325 },
  { x: 887, maxHeight: 195 },
  { x: 960, maxHeight: 105 },
];

export const OS_NAMES: Record<OsId, string> = {
  linux: "Linux",
  windows: "Windows",
  mac: "macOS",
  phone: "your phone",
  other: "your system",
};

export const COMING_SOON_OS_NAMES: Partial<Record<OsId, string>> = {
  windows: "Windows",
  mac: "macOS",
};

export const SECTION_LANGUAGES: Array<{
  native: string;
  english: string;
  wordmark: string;
  sentence: string;
}> = [
  {
    native: "हिन्दी",
    english: "Hindi",
    wordmark: "बकबक",
    sentence: "कल सुबह की meeting ग्यारह बजे रख लेते हैं।",
  },
  {
    native: "বাংলা",
    english: "Bengali",
    wordmark: "বকবক",
    sentence: "আমি কাল office যাব না, ভাই।",
  },
  {
    native: "English",
    english: "English",
    wordmark: "BakBak",
    sentence: "Let's move the meeting to ten tomorrow.",
  },
  {
    native: "தமிழ்",
    english: "Tamil",
    wordmark: "பக்பக்",
    sentence: "நாளைக்கு meeting பத்து மணிக்கு.",
  },
  {
    native: "తెలుగు",
    english: "Telugu",
    wordmark: "బక్‌బక్",
    sentence: "రేపు meeting పది గంటలకు.",
  },
  {
    native: "मराठी",
    english: "Marathi",
    wordmark: "बकबक",
    sentence: "उद्या meeting दहा वाजता आहे.",
  },
  {
    native: "ગુજરાતી",
    english: "Gujarati",
    wordmark: "બકબક",
    sentence: "કાલે meeting દસ વાગ્યે છે.",
  },
  {
    native: "ಕನ್ನಡ",
    english: "Kannada",
    wordmark: "ಬಕ್‌ಬಕ್",
    sentence: "ನಾಳೆ meeting ಹತ್ತು ಗಂಟೆಗೆ.",
  },
  {
    native: "മലയാളം",
    english: "Malayalam",
    wordmark: "ബക്‌ബക്",
    sentence: "നാളെ meeting പത്ത് മണിക്ക്.",
  },
  {
    native: "ਪੰਜਾਬੀ",
    english: "Punjabi",
    wordmark: "ਬਕਬਕ",
    sentence: "ਕੱਲ੍ਹ meeting ਦਸ ਵਜੇ ਹੈ।",
  },
  {
    native: "অসমীয়া",
    english: "Assamese",
    wordmark: "বকবক",
    sentence: "কাইলৈ meeting দহ বজাত।",
  },
];

export const RAW_CLEAN_SAMPLES: Array<{ raw: string; clean: string }> = [
  {
    raw: "hey sam can we move the call to thursday i think that works better for both of us",
    clean: "Hey Sam, can we move the call to Thursday? I think that works better for both of us.",
  },
  {
    raw: "remind me to send the invoice to rahul before friday and cc accounts",
    clean: "Remind me to send the invoice to Rahul before Friday, and cc Accounts.",
  },
  {
    raw: "im running ten minutes late start without me",
    clean: "I'm running ten minutes late. Start without me.",
  },
];

export const RACE_SENTENCE =
  "Let's move the planning call to Thursday afternoon, and I'll send the notes to everyone before then.";

export const MIXED_BUBBLES: Array<{ label: string; text: string }> = [
  { label: "Hindi + English", text: "कल सुबह demo रखते हैं" },
  { label: "Bengali + English", text: "আজ একটু late হবে" },
  { label: "Tamil + English", text: "நாளைக்கு release notes எழுதணும்" },
];

export const SUPPORTED_APPS = ["Browser", "Editor", "Chat", "Email", "Notes"];

export const SHORTCUT_COMBOS = [
  ["ctrl", "alt", "space"],
  ["ctrl", "shift", "d"],
  ["super", "space"],
];

export const USE_CASE_ITEMS: TextPair[] = [
  {
    id: "long",
    title: "Long messages",
    description: "Say the whole paragraph instead of thumbing through it.",
  },
  {
    id: "notes",
    title: "Notes while you think",
    description: "Talk through an idea and keep it as text.",
  },
  {
    id: "code",
    title: "Code comments and commits",
    description: "Dictate the explanation, keep your hands on the keyboard for the code.",
  },
  {
    id: "script",
    title: "Writing in your language",
    description: "No switching keyboard layouts for Hindi, Bengali, Tamil and more.",
  },
  {
    id: "wrists",
    title: "Sore wrists",
    description: "Type less on days when typing hurts.",
  },
  {
    id: "private",
    title: "Private work",
    description: "Keep client names, emails, and unpublished drafts on your own computer.",
  },
];

export const FAQ_ENTRIES: Array<{ question: string; answer: string }> = [
  {
    question: "Is BakBak free?",
    answer:
      "Yes. BakBak is free and open source under the GPL-3.0-or-later license, with no account or subscription.",
  },
  {
    question: "Does my voice leave my computer?",
    answer:
      "No. Everything is transcribed locally on your device, and no audio recordings are uploaded.",
  },
  {
    question: "Does it need an internet connection?",
    answer:
      "Not once your languages are set up. You can work offline or in airplane mode and keep dictating.",
  },
  {
    question: "Can I mix English into Hindi or Bengali?",
    answer:
      "Yes. Speak naturally mid-sentence and switch between English and your primary language without toggling anything.",
  },
  {
    question: "Which apps can I dictate into?",
    answer:
      "Any app with a text field. Release the shortcut and BakBak pastes straight into your focused chat, email, note, browser, or editor.",
  },
  {
    question: "Can I change the shortcut or switch to tap mode?",
    answer:
      "Yes. Ctrl+Alt+Space is the default hold-to-talk keybind, and you can record a new shortcut or switch modes anytime in Settings.",
  },
];

export const INSTALL_PACKAGES: InstallMethod[] = [
  {
    id: "arch",
    label: "Arch",
    commands: ["yay -S bakbak-bin"],
    note: "Also on the AUR: bakbak (builds the tagged release) and bakbak-git (latest main).",
  },
  {
    id: "deb",
    label: "Ubuntu / Debian",
    commands: ["sudo apt install ./bakbak_*.deb"],
    note: "Download the .deb from the latest release first.",
  },
  {
    id: "rpm",
    label: "Fedora",
    commands: ["sudo dnf install ./bakbak-*.rpm"],
    note: "Download the .rpm from the latest release first.",
  },
  {
    id: "appimage",
    label: "AppImage",
    commands: ["chmod +x BakBak-*.AppImage", "./BakBak-*.AppImage"],
    note: "Needs a few host audio and desktop libraries.",
  },
  {
    id: "tarball",
    label: "Tarball",
    commands: [
      "tar -xzf bakbak-*-linux-x86_64.tar.gz",
      "cd bakbak-*-linux-x86_64",
      "./bakbak --settings",
    ],
    note: "Verify with sha256sum -c SHA256SUMS.",
  },
  {
    id: "nix",
    label: "NixOS",
    commands: null,
    note: "A Nix flake is planned and not available yet.",
  },
];
