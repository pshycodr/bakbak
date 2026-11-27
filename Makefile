.PHONY: run

export HF_HOME := $(CURDIR)/.cache/huggingface
export HF_HUB_CACHE := $(HF_HOME)/hub
export HF_XET_CACHE := $(HF_HOME)/xet

run:
	uv run src/main.py $(AUDIO)
