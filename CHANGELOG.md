# Changelog

All notable changes to BakBak are documented in this file.

## [1.1.2] - 2026-12-29

### Security

- **User-scoped single-instance IPC socket:** Placed the local IPC socket inside `XDG_RUNTIME_DIR` (when available and within Unix socket path limits) with a per-user UID suffix fallback and `UserAccessOption` permissions so separate users on the same host cannot collide or interfere.
- **HTTPS-only default Hugging Face downloads:** Updated `is_allowed_url()` to reject plaintext `http://` URLs for default Hugging Face hosts while keeping `http://` allowed only for explicitly configured test `extra_hosts`.

### Fixed

- **Finished signal when models are already installed:** Emitted `queue_finished` once at the end of `DownloadManager.start()` when no transfers are active or queued.
- **Removed models reappearing or staying failed:** Removed matching `local/` and `hub/`/direct snapshot cache directories inside `models_dir` in `remove_model_files()`, added `AsyncDownloadManager.clear_state()`, and cleared cached state on UI removal.
- **Hima-only CLI auto-language routing:** Routed `language=None` to `engine_for("hi")` in `Pipeline.run()` when `effective_english_engine` is `"hima"` instead of defaulting to the English model.
- **English formatter gating and Pipeline UI alignment:** Gated S1-mini formatting in `Pipeline.run()` and `LiveSession` with `should_format_english()` so English text containing any non-ASCII/outside character is pasted as is, and enabled the formatter toggle and `s1-mini` requirement when Hima handles English.
- **Microphone stream leak and long-recording performance:** Closed the PortAudio stream if `stream.start()` raises and updated `Recorder.read_since()` to concatenate only the trailing chunks covering `[start_sample, total)`.
- **Pill status label on copy-only delivery:** Returned the `paste()` result from `output.deliver()` when `auto_paste` is enabled, forwarded `label` in `Bubble.show_done()`, and rendered `ctx.label_override or "Done"` in `DoneState.paint()`.
- **Multilingual Sherpa language selection:** Parameterized `canary-180m-flash` and `cohere-transcribe-03-2026` recognizers with the requested language and rebuilt on language changes via `SherpaBackend._ensure_language()`.
- **Folder picker hang and subprocess environment:** Added a 30 s timeout and `finally` DBus signal disconnect in `_pick_via_portal()`, and stripped `LD_LIBRARY_PATH` when invoking `zenity` and `kdialog`.
- **Keyboard drop on transient `BlockingIOError`:** Caught `BlockingIOError` before `OSError` in `HotkeyListener.run()` so `EAGAIN` reads do not unregister the device.
- **Onboarding default label, move error handling, and shutdown timeout:** Compared the onboarding folder label against `user_models_dir()`, caught `OSError` around `move_models()` with a warning dialog, and removed the unbounded second `session.wait()` call in `LiveApp.stop()`.
- **Docs and UI copy alignment:** Updated `clear` and `s1-mini` sizes and `s1-mini` subtitle in `catalog.py`, CLI usage text in `src/main.py`, cancel modal copy in `models_modals.py`, and formatting note in `README.md`.
- **Settings test screenshot output:** Wrote `test_real_settings_window_screenshots` outputs to a `TemporaryDirectory` instead of `reports/settings/` inside the repository.

## [1.1.1] - 2026-12-28

### Fixed

- **Clear Natural loading:** Resolved `clear_file` through `registry.json` in `src/models/clear.py` instead of hardcoding `clear-studio`.
- **Download verification and Settings consistency (#7):** Reset `_current_file_offset` before emitting verified progress on multi-file models, resolved legacy catalog IDs and specs to real `registry.json` entries (with pinned revisions, exact sizes, and SHA-256 verification), and honored `settings.roles["english"]` on Settings save.
- **Settings remove and retry for registry IDs:** Shared `_resolve_draft_entry()` between `_on_remove_model()` and `_on_retry_model()` using `registry.json` and `models.download.remove_model_files()`.
- **>2 GiB download progress overflow:** Changed byte-count Qt signal arguments from 32-bit `int` to `object` in `ModelTransfer`, `AsyncDownloadManager`, `DownloadManager`, and `SlicedHashVerifier` to prevent `OverflowError` / `SystemError` on models over 2 GiB (such as `whisper-large-v3` and `cohere-transcribe-03-2026`).
- **Disk and open errors during download:** Guarded `ModelTransfer._fail()` against re-entry, aborted and cleared `_reply` on failure, and returned early when `_ensure_open_file()` fails so `finished` fires once with the real error message.
- **Empty or corrupt size-0 files:** Added `is_valid_model_file()` to reject 0-byte files and verify SHA-256 when `size == 0` and a digest is provided, reused in both `storage._has_all_files()` and `ModelTransfer._next_file()`.
- **Onboarding HTTP 4xx retry and cancellation:** Treated HTTP 4xx responses as hard errors instead of retrying forever, cancelled active/queued downloads on hard failure, and delegated `_back_to_models()` to `_cancel_and_back()`.
- **Default English model alignment:** Updated onboarding `DEFAULT_EN_MODEL` from `parakeet-unified-en-0.6b` to `whisper-small.en` so all screens agree by default.
- **Cancelled dictation still pasting:** Added `self._cancelled` checks after detection, model loading, cleaning, each final chunk transcription, formatting, and before `output.deliver()` / `finished_result.emit()` in `LiveSession.run()`.
- **Unexpected dictation errors:** Caught `Exception` in `LiveSession.run()`, logged the traceback, safely stopped the recorder, and emitted `failed` so the mic does not stay open and the pill does not get stuck.
- **Invalid hotkey startup crash:** Added `_safe_parse_chord()` in `HotkeyListener` to warn and fall back to default hotkeys (or empty chord guarded with `bool(...)`) instead of crashing on `ValueError`.
- **On-demand model unloading while running:** Replaced boolean `_pinned` with refcount `_pin_count` in `OnDemand` and routed `_call()` through `acquire()` / `finally: release()` so `mark_stale()` defers unloading until calls finish.
- **Models page cancel button hit-test:** Marked `ProgressRing` with `WA_TransparentForMouseEvents` and raised `_cancel_btn` so clicking the cross button cancels the download instead of opening the details sidebar.
- **Models page polish:** Preserved download progress across state refreshes, propagated unsaved theme changes to row/drawer icons and progress rings, and cached `detect_hardware()` per `models_dir`.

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
