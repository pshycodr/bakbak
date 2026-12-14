#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${OUTPUT_DIR:-$ROOT_DIR/dist/nuitka}"

mkdir -p "$OUTPUT_DIR"

VERSION_FILE="$OUTPUT_DIR/VERSION"
uv run python -c '
import tomllib
from pathlib import Path
data = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
print(data["project"]["version"])
' > "$VERSION_FILE"

export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

exec uv run python -m nuitka \
  --standalone \
  --assume-yes-for-downloads \
  --enable-plugin=pyside6 \
  --include-qt-plugins=platforms,imageformats,iconengines \
  --include-data-dir="$ROOT_DIR/assets=assets" \
  --include-data-files="$ROOT_DIR/src/models/registry.json=models/registry.json" \
  --include-data-files="$VERSION_FILE=constants/VERSION" \
  --output-dir="$OUTPUT_DIR" \
  --output-filename=bakbak \
  --include-package=app \
  --include-package=audio \
  --include-package=constants \
  --include-package=core \
  --include-package=models \
  --include-package=numpy.core \
  --include-package=schemas \
  --include-package=system \
  --include-package=ui \
  --include-package-data=faster_whisper \
  --include-package-data=onnx_asr \
  --include-package-data=sherpa_onnx \
  --nofollow-import-to=torch \
  --nofollow-import-to=transformers \
  "$@" \
  "$ROOT_DIR/src/main.py"
