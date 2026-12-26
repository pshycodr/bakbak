# Changelog

All notable changes to BakBak are documented in this file.

## [1.1.0] - 2026-12-26

### Added

- Hands-free dictation mode with configurable trigger (`double_last_key` or `dedicated_hotkey`), double-tap timing window, maximum recording length, and `Esc` cancellation.
- New pill animations for hands-free mode: armed keycap hint, lift-off sparks, label swap, and cancel shake.
- Redesigned first-run onboarding wizard with language selection, model selection page, details drawer, cancel confirmation modal, native Linux XDG Desktop Portal folder picker (`QtDBus`), and a mini runner game while models download.
- Bundled SIL OFL onboarding fonts (`Anek` scripts, `Bricolage Grotesque`, `Figtree`) and mascot assets.
- Hands-free preview tool (`tools/hands_free_preview.py`).
- In-app update notification card at the bottom of the Settings sidebar with a once-per-calendar-day GitHub Releases check (silent when offline), bold version notice, dismiss button, and "See what's new" browser link.

### Changed

- Refactored `release.yml` into a parallel DAG (`verify`, single `build-linux` Nuitka build, parallel matrix tests for tarball/`.deb`/`.rpm`/AppImage, `assets` collector/verifier, and direct `workflow_call` AUR publish jobs).

### Fixed

- Model resolution across pipeline, cleaner, formatter, and catalog for both registry-managed (`<registry_id>@<sha>`) and legacy (`<spec.model_id>@<revision>`) directories (fixes "Model not installed" errors and stuck setup completion after download on `.deb`, `.rpm`, and AppImage).
- Download reliability: explicit 60 s transfer idle timeout, automatic retry with backoff on transient network errors/timeouts, working `.part` resume for unknown sizes (`expected_size == 0`) and direct verification when already complete, preserved `.part` files on resumable failures, and aggregated `overall_progress` in `DownloadManager`.
- Second-instance guard: launching `bakbak` while already running now pings the existing instance and exits instead of taking over the IPC socket and running a duplicate hotkey listener.
- `super`/`meta`/`win` paste modifier support in `ydotool` command construction, plus guard against unknown modifiers.
- Autostart sync on startup, fallback config path, and frozen binary preference.
- Hotkey listener session-stop guard and safe retirement of running listener threads.
- Qt widget/manager cleanup in UI and download unit tests to prevent offscreen `SIGSEGV` crashes in CI.

## [1.0.0] - 2026-12-17

### Added

- Offline push-to-talk voice dictation with animated floating pill and live typewriter transcript.
- Multi-model registry and role-based routing (`English`, `Indian languages`, `Other languages`) supporting `faster-whisper`, `hima-asr-onnx-int8`, `sherpa-onnx` (`parakeet-unified-en-0.6b` and others), and `onnx-asr`.
- Speech noise cleanup (`clear-studio.onnx` and `clear-natural.onnx`) via ONNX Runtime and `deepfilterlib`.
- Automatic English formatting and punctuation via `s1-mini` (`llama-cpp-python` built with `GGML_NATIVE=OFF` and `AVX2`/`FMA`/`F16C`).
- PySide6 Settings window, system tray icon, single-instance handling, and async Hugging Face model download manager with resume and SHA-256 verification.
- On-demand model loading and unloading with `gc.collect()` and Linux `malloc_trim(0)`, plus lazy inference imports for low idle memory.
- Cross-platform path and version helpers, `bakbak --version`, and `bakbak --self-test`.
- Portable Ubuntu 22.04 Nuitka standalone build producing `.tar.gz`, `.deb`, `.rpm`, `.AppImage` (with bundled ALSA-only PortAudio), and `SHA256SUMS`.
- AUR packaging definitions for `bakbak`, `bakbak-bin`, and `bakbak-git`.
- GitHub Actions CI, Linux release, and AUR publishing workflows, plus `LICENSE` (`GPL-3.0-or-later`), `THIRD_PARTY_NOTICES`, and `docs/install.md`.
