# Contributing to BakBak

> **External pull requests are not being accepted at the moment**, so development can move quickly.
> Bug reports, testing feedback and feature suggestions are welcome through
> [GitHub Issues](https://github.com/pshycodr/bakbak/issues).

## Development Setup

### Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- System libraries (Linux): `portaudio`, `libsndfile`, `gcc`, `cmake`, `cargo`/`rustc` (for building `deepfilterlib` and `llama-cpp-python`), plus Qt6 XCB/Wayland runtime libraries.

### Clone and install

```sh
git clone https://github.com/pshycodr/bakbak.git
cd bakbak
uv sync
```

To build `llama-cpp-python` with portable CPU flags matching release builds:

```sh
CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON" \
  FORCE_CMAKE=1 \
  uv pip install --no-cache --reinstall-package llama-cpp-python --no-binary llama-cpp-python "llama-cpp-python==0.3.38"
```

Install pre-commit hooks:

```sh
uv run pre-commit install
```

### Run locally

```sh
make run        # Start background dictation app
make settings   # Open settings window
make check      # Run ruff, format-check, basedpyright, and unit tests
```

## Checks

Run `make check` before every commit. It executes:

1. `uv run ruff check src/ test/`
2. `uv run ruff format --check src/ test/`
3. `uv run python scripts/check_types.py` (basedpyright baseline check; new or changed code must introduce zero new errors)
4. `QT_QPA_PLATFORM=offscreen uv run python -m unittest discover -s test -v`

## Architecture and Code Layout

`src/` is the import root (never create a `src/types/` package; it shadows Python's built-in `types`).

- `src/app.py`: `LiveApp` tray, single-instance server, and live recording coordinator.
- `src/audio/`: Microphone capture (`recorder.py`) and Silero VAD speech gating (`speech_gate.py`).
- `src/constants/`: Defaults, language codes, version helper (`version.py`), and `Settings` persistence (`settings.py`).
- `src/core/`: Pipeline orchestration (`pipeline.py`), live session (`live_session.py`), role routing (`roles.py`), and validation (`validation.py`).
- `src/models/`: On-demand loader (`lazy.py`), registry (`registry.py`, `registry.json`), backends (`backends/`), async Qt download manager (`download/`), Clear denoiser (`clear.py`), Hima ONNX (`hima_onnx.py`), and S1-mini formatter (`formatter.py`).
- `src/schemas/`: Dataclasses, enums, and protocols.
- `src/system/`: OS-specific adapters (`paths.py`, `hotkey.py`, `output.py`, `autostart.py`, `portaudio.py`, `self_test.py`, `single_instance.py`, `hardware.py`).
- `src/ui/`: PySide6 theme (`theme.py`), settings pages, floating overlay (`overlay.py`), and animated pill (`pill/`).
- `packaging/`: Linux (`build_in_ubuntu.sh`, `package_from_dist.sh`, `nfpm.yaml`) and AUR (`aur/{bakbak,bakbak-bin,bakbak-git}`) packaging files.
- `scripts/`: Build, test, and release automation (`build_nuitka.py`, `build_linux_packages.sh`, `test_linux_packages.sh`, `aur_publish.sh`, `check_types.py`).

## Project Rules

- **No `torch` or `transformers`:** Enforced by `test/test_backends.py` and excluded in Nuitka builds.
- **No new multithreading or multiprocessing:** Enforced by `test/test_no_concurrency.py` allow-list. Model downloads use Qt `QNetworkAccessManager`.
- **Keep `av` and `deepfilterlib`:** Both are required runtime dependencies.
- **Offline inference:** Inference must never make network requests (`HF_HUB_OFFLINE=1`, `local_files_only=True`).
- **Lazy loading:** Keep heavy inference imports inside `OnDemand` loaders in `src/core/pipeline.py` so GUI startup stays fast and low-memory.
- **Self-test coverage:** Every module under `src/` must be listed in `src/system/self_test.py` (`test/test_self_test.py` enforces this).
- **Code style:** Type hints on all functions, small focused modules, no em dashes or en dashes in code, comments, docs, or commit messages.

## Commits and Pull Requests

- Use **Conventional Commits**: `type(scope): imperative summary` (e.g. `feat(ui): add model search filter`), lowercase after colon, under 72 characters, no trailing period.
- One logical change per commit.
- External pull requests are currently closed. Run `make check` and confirm all tests and type checks pass before merging any change.

## Packaging and Release Steps

1. Build all Linux release artifacts in the Ubuntu 22.04 container:
   ```sh
   scripts/build_linux_packages.sh
   ```
2. Test `.tar.gz`, `.deb`, `.rpm`, and `.AppImage` across clean distro containers:
   ```sh
   scripts/test_linux_packages.sh
   ```
3. For a release:
   - Ensure `pyproject.toml` version matches the intended `vX.Y.Z` tag and update `CHANGELOG.md`.
   - Push `main`, then create and push an annotated tag `git tag -a vX.Y.Z -m "Release vX.Y.Z" && git push origin vX.Y.Z`.
   - Create and publish the GitHub Release for `vX.Y.Z`.
   - GitHub Actions (`release.yml`) builds, tests, uploads the Linux release assets to the published release, and then triggers `aur-bakbak.yml` and `aur-bakbak-bin.yml`.

## Trademark Notice

Source code contributions are licensed under `GPL-3.0-or-later`. The **BakBak** name and logo (`assets/logo.png`, `assets/icons/`) remain reserved and may not be reused for forks or third-party distributions without permission.
