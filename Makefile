.PHONY: help run settings cli lint format format-check test check linux-packages test-linux-packages

export HF_HOME := $(CURDIR)/.cache/huggingface
export HF_HUB_CACHE := $(HF_HOME)/hub
export HF_XET_CACHE := $(HF_HOME)/xet

help:
	@echo "Targets:"
	@echo "  make run                       Launch BakBak live dictation"
	@echo "  make settings                  Open BakBak settings window"
	@echo "  make cli AUDIO=path [LANG=en]  Transcribe an audio file via CLI"
	@echo "  make lint                      Run ruff linter"
	@echo "  make format                    Format code with ruff"
	@echo "  make format-check              Check formatting with ruff"
	@echo "  make test                      Run unit tests"
	@echo "  make check                     Run lint, format-check, and tests"
	@echo "  make linux-packages            Build tarball, .deb, .rpm, AppImage, SHA256SUMS in Ubuntu 22.04 container"
	@echo "  make test-linux-packages       Test built Linux packages in clean containers"

run:
	uv run src/main.py

settings:
	uv run src/main.py --settings

cli:
	@test -n "$(AUDIO)" || (echo "usage: make cli AUDIO=path/to/file.wav [LANG=en]" && exit 1)
	uv run src/main.py "$(AUDIO)" $(LANG)

lint:
	uv run ruff check src/ test/

format:
	uv run ruff format src/ test/

format-check:
	uv run ruff format --check src/ test/

typecheck:
	uv run python scripts/check_types.py

test:
	QT_QPA_PLATFORM=offscreen uv run python -m unittest discover -s test -v

check: lint format-check typecheck test

linux-packages:
	scripts/build_linux_packages.sh

test-linux-packages:
	scripts/test_linux_packages.sh
