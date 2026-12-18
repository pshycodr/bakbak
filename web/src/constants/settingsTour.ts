import type { SettingsTourScene } from "@/types";

export const SETTINGS_TOUR_SCENES: SettingsTourScene[] = [
  {
    page: "Languages",
    isTamilOn: false,
    isRecording: false,
    shortcut: "Ctrl + Space",
    isStartAtLogin: false,
    isPasteAuto: false,
  },
  {
    page: "Languages",
    isTamilOn: true,
    isRecording: false,
    shortcut: "Ctrl + Space",
    isStartAtLogin: false,
    isPasteAuto: false,
  },
  {
    page: "General",
    isTamilOn: true,
    isRecording: true,
    shortcut: "Ctrl + Space",
    isStartAtLogin: false,
    isPasteAuto: false,
  },
  {
    page: "General",
    isTamilOn: true,
    isRecording: false,
    shortcut: "Super + V",
    isStartAtLogin: true,
    isPasteAuto: true,
  },
];
