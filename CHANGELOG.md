# Changelog

All notable changes to BakBak are documented in this file.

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
