<div align="center">
  <img src="assets/logo.png" alt="BakBak Logo" width="128">

# BakBak

  <p align="center">
    <i>Offline push-to-talk voice dictation for Linux</i>
  </p>

[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/)
[![CI](https://github.com/pshycodr/bakbak/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/pshycodr/bakbak/actions/workflows/ci.yml?query=branch=main)

</div>

---

## Overview

BakBak is a local voice dictation app for Linux. Hold a global shortcut (`ctrl+alt+space` by default), speak, and release. BakBak detects the spoken language, cleans background noise, transcribes your speech, formats English text, and pastes the result into the focused window.

---

## Screenshots

<div align="center">
  <img src="docs/screenshots/preview_dark.png" alt="BakBak floating pill in dark theme" width="45%">
  <img src="docs/screenshots/preview_light.png" alt="BakBak floating pill in light theme" width="45%">
</div>

<div align="center">
  <img src="docs/screenshots/models_dark.png" alt="BakBak Models settings page in dark theme" width="45%">
  <img src="docs/screenshots/models_light.png" alt="BakBak Models settings page in light theme" width="45%">
</div>

<div align="center">
  <img src="docs/screenshots/general_reorg_dark.png" alt="BakBak General settings page" width="60%">
</div>

---

## Features

- **Push-to-talk and hands-free dictation:** Non-focus-stealing floating pill with live audio level animation, typewriter transcript, hands-free mode (double-tap last key or dedicated hotkey), maximum length setting, and `Esc` cancel.
- **Redesigned onboarding wizard:** Guided first-run setup for languages, model selection, native desktop portal folder picking, resumable model downloads with live speed/ETA, and a mini runner game while downloading.
- **Per-language model routing:** Assign separate models for English, Indian languages, and other languages from the Models page.
- **Noise cleanup:** Studio (`clear-studio.onnx`) and Natural (`clear-natural.onnx`) speech enhancement modes.
- **English formatting:** Optional local formatting and punctuation cleanup with S1-mini (`s1-mini-q4_k_m.gguf`) on pure English transcripts.
- **On-demand memory management:** Models load when dictation starts and unload afterwards so idle memory stays low.
- **Settings window and system tray:** Configure hotkeys, microphone, languages, models, theme (System, Dark, Light), and autostart without editing config files.
- **CLI transcription:** Transcribe an audio file directly with `bakbak <audio_file> [language]`.

---

## Supported Languages

The UI language selector includes:

- English (`en`)
- Hindi (`hi`)
- Bengali (`bn`)
- Assamese (`as`)
- Gujarati (`gu`)
- Kannada (`kn`)
- Malayalam (`ml`)
- Marathi (`mr`)
- Punjabi (`pa`)
- Tamil (`ta`)
- Telugu (`te`)

Additional languages are supported depending on the selected model (for example Whisper multilingual and Hima ASR's Odia `or` support).

---

## Privacy

- All audio recording, voice activity detection, noise cleanup, transcription, and formatting run locally on your CPU.
- No audio or transcript is uploaded to any server.
- Network access is used when you download models from Hugging Face through the Settings window, and for a once-per-day check against GitHub Releases to notify you of new versions (no user data is sent). After download, inference runs completely offline.

---

## Requirements

- **OS:** Linux x86_64 (tested in clean containers on Ubuntu 22.04 and 24.04, Debian 12 and 13, Fedora 44 and 45, and Arch Linux AppImage).
- **CPU:** x86-64-v3 (`AVX2`, `FMA`, `F16C`, `BMI2`). No discrete GPU is required.
- **RAM:** At least 4 GB free RAM recommended (~144 to 315 MiB idle depending on build; ~1.3 to 1.7 GB peak during dictation).
- **Disk space:** ~775 MB for the application (~216 to 261 MB compressed package) plus space for the models you choose to download.

### Model Download Sizes

Models are not bundled in BakBak packages and are downloaded separately from Hugging Face:

| Model | Purpose | Download size |
|---|---|---|
| `hima-asr-onnx-int8` | Indian languages and English | 575.2 MiB |
| `whisper-small.en` | English transcription | 463.6 MiB |
| `parakeet-unified-en-0.6b` | English transcription (experimental) | 632.3 MiB |
| `s1-mini` | English punctuation and formatting | 461.8 MiB |
| `language-detector` | Spoken language detection | 141.0 MiB |
| `clear-studio` / `clear-natural` | Speech noise cleanup | 23.7 MiB each |

Additional models (`whisper-tiny` through `whisper-large-v3`, `parakeet-tdt`, `canary`, `sensevoice-small`, `qwen3-asr-0.6b`, and others) are listed in the in-app Models page.

---

## Installation

### Arch Linux (AUR)

Three AUR packages are available (`bakbak-bin` for the prebuilt binary, `bakbak` to build from the tagged source release, and `bakbak-git` for the latest `main` branch):

```sh
yay -S bakbak-bin
```

### Linux Release Packages

Grab the latest release files from [GitHub Releases](https://github.com/pshycodr/bakbak/releases) and verify checksums with `sha256sum -c SHA256SUMS`.

### Debian / Ubuntu (`.deb`)

```sh
sudo apt install ./bakbak_*.deb
```

### Fedora (`.rpm`)

```sh
sudo dnf install ./bakbak-*.rpm
```

### AppImage

The AppImage bundles Python, Qt, and its own ALSA-only PortAudio library (`libportaudio.so.2`):

```sh
chmod +x BakBak-*.AppImage
./BakBak-*.AppImage
```

### Tarball (`.tar.gz`)

```sh
tar -xzf bakbak-*-linux-x86_64.tar.gz
cd bakbak-*-linux-x86_64
./bakbak --version
./bakbak --settings
```

See [docs/install.md](docs/install.md) for full details, build-from-source steps, and required host libraries.

### Windows and macOS

Windows (`x86_64` installer) and macOS (`arm64` `.app`/`.dmg`) builds are planned and not available yet.

---

## Usage and Hotkey Setup

### 1. Grant `input` group access (Linux)

BakBak reads global push-to-talk key events through Linux `evdev` (`/dev/input/event*`), which requires membership in the `input` group:

```sh
sudo usermod -aG input "$USER"
```

Log out and back in for the group change to take effect. Note that membership in the `input` group grants read access to local input devices for processes running under your user account.

### 2. First run

1. Start BakBak from your application launcher or run `bakbak --settings` to open the Settings window.
2. Open the **Models** page and download the models you need (for example `clear-studio`, `language-detector`, `whisper-small.en` or `hima-asr-onnx-int8`, and `s1-mini`).
3. Hold `ctrl+alt+space` (configurable in **General**), speak, and release.

### Useful CLI commands

```sh
bakbak --version
bakbak --self-test
bakbak --settings
bakbak path/to/audio.wav [language]
```

---

## Desktop Environment Support

| Desktop / Session | Global Hotkey (`evdev`) | Clipboard Copy | Auto-Paste | Status |
|---|---|---|---|---|
| **Hyprland (Wayland)** | `evdev` | `wl-copy` | `wtype` | Untested in live desktop session (used on maintainer setup) |
| **GNOME (Wayland)** | `evdev` | `wl-copy` | `ydotool` fallback or manual `Ctrl+V` | Untested |
| **KDE Plasma (Wayland)** | `evdev` | `wl-copy` | `ydotool` fallback or manual `Ctrl+V` | Untested |
| **X11** | `evdev` | `xclip` / `xsel` | `xdotool` | Untested |

**GNOME and KDE Wayland paste limitation:** Neither Mutter (GNOME) nor KWin (KDE) supports the `zwp_virtual_keyboard_v1` Wayland protocol used by `wtype`. On GNOME and KDE Wayland, BakBak falls back to `ydotool` if `ydotoold` is running and `/dev/uinput` is accessible; otherwise, BakBak copies the transcript to the clipboard so you can paste it with `Ctrl+V`.

---

## Troubleshooting

- **Hotkey does not trigger:** Confirm your user is in the `input` group (`groups`), and log out and back in after adding it.
- **Text is copied but not pasted on GNOME/KDE Wayland:** Start `ydotoold` with `/dev/uinput` access, or disable auto-paste and paste with `Ctrl+V`.
- **"Model not installed. Open settings."**: Open `bakbak --settings` -> **Models** and download the required models for your enabled languages.
- **Verify installation:** Run `bakbak --version` and `QT_QPA_PLATFORM=offscreen bakbak --self-test`.

---

## Contributing

BakBak isn't accepting external pull requests at the moment. Bug reports and feature suggestions are welcome through [GitHub Issues](https://github.com/pshycodr/bakbak/issues). See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

---

## License, Trademark, and Credits

- **Code license:** BakBak source code is licensed under the GNU General Public License v3.0 or later ([LICENSE](LICENSE)). Third-party software notices are in [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES).
- **Name and logo:** The **BakBak** name and the BakBak logo (`assets/logo.png`, `assets/icons/`) are not licensed for reuse. You may not reuse the BakBak name or logo for forks, derivative distributions, or other projects without permission from [hello@anishroy.dev](mailto:hello@anishroy.dev).
- **Models and upstream projects:**
  - [OpenAI Whisper](https://github.com/openai/whisper) and [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
  - [Prahaladha/hima-asr-ONNX](https://huggingface.co/Prahaladha/hima-asr-ONNX) (Apache-2.0 code; Gemma Terms of Use apply to checkpoints)
  - [NVIDIA Parakeet / Canary](https://huggingface.co/nvidia) and [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)
  - [Desert Ant Labs Clear](https://huggingface.co/desert-ant-labs/clear) and [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet)
  - [Superwhisper S1-mini](https://huggingface.co/superwhisper/s1-mini-GGUF) and [llama-cpp-python](https://github.com/abetlen/llama-cpp-python)
  - [Silero VAD](https://github.com/snakers4/silero-vad)
