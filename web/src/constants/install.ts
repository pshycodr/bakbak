import type { CliCommand, DesktopRow, InstallTab, ModelRow, RequirementItem } from "@/types";

export const INSTALL_TABS: InstallTab[] = [
  {
    id: "arch",
    label: "Arch (AUR)",
    command: "yay -S bakbak-bin",
    note: "Also on the AUR: bakbak builds the tagged source release, and bakbak-git tracks the latest main branch.",
  },
  {
    id: "deb",
    label: "Ubuntu / Debian",
    command: "sudo apt install ./bakbak_*.deb",
    note: "Download the .deb package from the latest GitHub release first, then run this in the folder where it was saved.",
  },
  {
    id: "rpm",
    label: "Fedora",
    command: "sudo dnf install ./bakbak-*.rpm",
    note: "Download the .rpm package from the latest GitHub release first, then run this in the folder where it was saved.",
  },
  {
    id: "appimage",
    label: "AppImage",
    command: "chmod +x BakBak-*.AppImage\n./BakBak-*.AppImage",
    note: "The AppImage bundles Python, Qt and its own ALSA-only PortAudio library (libportaudio.so.2).",
  },
  {
    id: "tarball",
    label: "Tarball",
    command:
      "tar -xzf bakbak-*-linux-x86_64.tar.gz\ncd bakbak-*-linux-x86_64\n./bakbak --version\n./bakbak --settings",
    note: "A plain archive for Linux x86_64. Extract it, check the version, then open settings.",
  },
];

export const CHECKSUM_COMMAND = "sha256sum -c SHA256SUMS";

export const INPUT_GROUP_COMMAND = 'sudo usermod -aG input "$USER"';

export const REQUIREMENT_ITEMS: RequirementItem[] = [
  {
    id: "os",
    label: "System",
    value: "Linux x86_64",
    detail: "Tested on Ubuntu 22.04 and 24.04, Debian 12 and 13, Fedora 44 and 45, and Arch Linux.",
  },
  {
    id: "cpu",
    label: "Processor",
    value: "Standard 64-bit CPU",
    detail: "No dedicated graphics card required. Everything runs directly on your laptop.",
  },
  {
    id: "ram",
    label: "Memory",
    value: "4 GB free RAM",
    detail: "Designed to run comfortably alongside your browser, editor, and chat apps.",
  },
  {
    id: "mic",
    label: "Audio",
    value: "Any microphone",
    detail: "Works with built-in laptop mics, USB headsets, or Bluetooth microphones.",
  },
];

export const MODEL_ROWS: ModelRow[] = [
  {
    id: "hima",
    name: "hima-asr-onnx-int8",
    purpose: "Indian languages and English, including mixed speech",
    size: "575.2 MiB",
  },
  {
    id: "whisper-small-en",
    name: "whisper-small.en",
    purpose: "English transcription (default)",
    size: "463.6 MiB",
  },
  {
    id: "parakeet",
    name: "parakeet-unified-en-0.6b",
    purpose: "English transcription",
    size: "632.3 MiB",
    isExperimental: true,
  },
  {
    id: "s1-mini",
    name: "s1-mini",
    purpose: "English punctuation, style and structure",
    size: "461.8 MiB",
  },
  {
    id: "language-detector",
    name: "language-detector",
    purpose: "Spoken language detection",
    size: "141.0 MiB",
  },
  {
    id: "clear",
    name: "clear-studio / clear-natural",
    purpose: "Speech noise cleanup, pick one",
    size: "23.7 MiB each",
  },
];

export const DESKTOP_ROWS: DesktopRow[] = [
  {
    id: "hyprland",
    session: "Hyprland (Wayland)",
    hotkey: "evdev",
    copy: "wl-copy",
    paste: "wtype",
    status: "Used on the maintainer setup, untested in a live desktop session",
  },
  {
    id: "gnome",
    session: "GNOME (Wayland)",
    hotkey: "evdev",
    copy: "wl-copy",
    paste: "ydotool fallback or manual Ctrl+V",
    status: "Untested in a live desktop session",
  },
  {
    id: "kde",
    session: "KDE Plasma (Wayland)",
    hotkey: "evdev",
    copy: "wl-copy",
    paste: "ydotool fallback or manual Ctrl+V",
    status: "Untested in a live desktop session",
  },
  {
    id: "x11",
    session: "X11",
    hotkey: "evdev",
    copy: "xclip / xsel",
    paste: "xdotool",
    status: "Untested in a live desktop session",
  },
];

export const CLI_COMMANDS: CliCommand[] = [
  { id: "version", command: "bakbak --version", description: "Print the installed version." },
  {
    id: "self-test",
    command: "QT_QPA_PLATFORM=offscreen bakbak --self-test",
    description: "Check that the install starts cleanly without a display.",
  },
  {
    id: "settings",
    command: "bakbak --settings",
    description: "Open the settings window to pick languages and shortcuts.",
  },
  {
    id: "transcribe",
    command: "bakbak path/to/audio.wav [language]",
    description: "Transcribe an audio file directly from the terminal.",
  },
];

export const FIRST_RUN_STEPS: string[] = [
  "Install BakBak with the package for your distribution.",
  "Join the input group and log out and back in so global hotkeys work.",
  "Launch BakBak and open Settings to pick your languages and shortcut.",
  "Hold Ctrl + Alt + Space in any text field, speak, and release.",
];

export const LANGUAGE_LIST: string[] = [
  "English",
  "Hindi",
  "Bengali",
  "Assamese",
  "Gujarati",
  "Kannada",
  "Malayalam",
  "Marathi",
  "Punjabi",
  "Tamil",
  "Telugu",
];
