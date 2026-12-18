import type { BentoControlRow, BentoWindowSample } from "@/types";

export const BENTO_LISTEN_MS = 1600;
export const BENTO_DONE_MS = 2800;
export const BENTO_KEYS_HOLD_MS = 1250;
export const BENTO_KEYS_RELEASE_MS = 1400;
export const BENTO_KEYS_IDLE_MS = 950;
export const BENTO_SCRIPTS_CYCLE_MS = 2800;

export const BENTO_WINDOW_SAMPLES: BentoWindowSample[] = [
  {
    id: "chat",
    appLabel: "Team Chat · #product",
    dictated: "कल सुबह दस बजे review रख लेते हैं, all updates are ready.",
    langBadge: "Chat",
  },
  {
    id: "notes",
    appLabel: "Notes · Weekly Draft",
    dictated: "আজ afternoon-এ release notes পাঠিয়ে দেব।",
    langBadge: "Notes",
  },
  {
    id: "editor",
    appLabel: "Editor · README.md",
    dictated: "Hold Ctrl+Alt+Space, speak naturally, and let go to paste.",
    langBadge: "Editor",
  },
];

export const BENTO_KEY_PRESETS: Array<{ label: string; keys: string[] }> = [
  { label: "Default", keys: ["ctrl", "alt", "space"] },
  { label: "Quick key", keys: ["super", "space"] },
  { label: "Tap toggle", keys: ["ctrl", "shift", "d"] },
];

export const BENTO_SCRIPT_ITEMS: Array<{ native: string; wordmark: string }> = [
  { native: "हिन्दी", wordmark: "बकबक" },
  { native: "বাংলা", wordmark: "বকবক" },
  { native: "தமிழ்", wordmark: "பக்பக்" },
  { native: "English", wordmark: "BakBak" },
  { native: "తెలుగు", wordmark: "బక్‌బక్" },
  { native: "मराठी", wordmark: "बकबक" },
];

export const BENTO_CONTROL_ROWS: BentoControlRow[] = [
  { id: "autostart", label: "Launch at login", detail: "Starts quietly in the background" },
  { id: "autopaste", label: "Auto-paste at cursor", detail: "Types straight into your active app" },
  { id: "pause-media", label: "Mute media on hold", detail: "Lowers playback while speaking" },
];
