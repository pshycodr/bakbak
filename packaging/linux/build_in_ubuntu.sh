#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export PATH="/root/.local/bin:/root/.cargo/bin:$PATH"

IS_PREBUILT=0
if [ -d /opt/bakbak-venv ] && [ -f /opt/appimage-libs/libportaudio.so.2 ]; then
  IS_PREBUILT=1
  export PATH="/opt/bakbak-venv/bin:$PATH"
fi

if [ "$IS_PREBUILT" -eq 0 ]; then
  apt-get update
  apt-get install -y --no-install-recommends \
    ca-certificates curl git build-essential cmake patchelf ccache pkg-config \
    portaudio19-dev libasound2-dev libsndfile1-dev libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 \
    libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xinerama0 \
    libdbus-1-3 libfontconfig1 libwayland-client0 libwayland-cursor0 libwayland-egl1 \
    file desktop-file-utils zstd xz-utils

  if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
  fi
  if ! command -v cargo >/dev/null 2>&1; then
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
  fi
fi

rm -rf /work
mkdir -p /work
tar -C /src --exclude=./.venv --exclude=./dist --exclude=./build --exclude=./.cache --exclude=./audio --exclude=./reports --exclude=./.git -cf - . | tar -C /work -xf -
cd /work

if [ -n "${CI:-}" ] || [ -n "${GITHUB_ACTIONS:-}" ]; then
  DEFAULT_JOBS="$(nproc)"
else
  DEFAULT_JOBS="4"
fi
export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-$DEFAULT_JOBS}"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-$DEFAULT_JOBS}"

if [ "$IS_PREBUILT" -eq 1 ]; then
  PYTHON_BIN="/opt/bakbak-venv/bin/python"
  APPIMAGE_LIBS_DIR="/opt/appimage-libs"
  "$PYTHON_BIN" -c "import llama_cpp; print('LLAMA_SYS:', llama_cpp.llama_print_system_info().decode())"
else
  uv sync --frozen --no-dev
  uv pip install "nuitka>=4.4.3"
  CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON" \
    FORCE_CMAKE=1 \
    uv pip install --no-cache --reinstall-package llama-cpp-python --no-binary llama-cpp-python "llama-cpp-python==0.3.38"

  uv run --no-sync python -c "import llama_cpp; print('LLAMA_SYS:', llama_cpp.llama_print_system_info().decode())"

  PA_VERSION=19.7.0
  PA_SHA256=5af29ba58bbdbb7bbcefaaecc77ec8fc413f0db6f4c4e286c40c3e1b83174fa0
  rm -rf /tmp/portaudio-${PA_VERSION} /tmp/portaudio-build /tmp/appimage-libs
  curl -LsSf "https://github.com/PortAudio/portaudio/archive/refs/tags/v${PA_VERSION}.tar.gz" -o /tmp/portaudio.tar.gz
  echo "${PA_SHA256}  /tmp/portaudio.tar.gz" | sha256sum -c -
  tar -xzf /tmp/portaudio.tar.gz -C /tmp
  cmake -S "/tmp/portaudio-${PA_VERSION}" -B /tmp/portaudio-build \
    -DCMAKE_BUILD_TYPE=Release -DPA_USE_ALSA=ON -DPA_USE_JACK=OFF \
    -DPA_BUILD_SHARED=ON -DPA_BUILD_STATIC=OFF -DPA_BUILD_TESTS=OFF -DPA_BUILD_EXAMPLES=OFF
  cmake --build /tmp/portaudio-build -j"$CMAKE_BUILD_PARALLEL_LEVEL"
  mkdir -p /tmp/appimage-libs
  PA_LIB="$(find /tmp/portaudio-build -name 'libportaudio.so' -type f | head -n1)"
  cp "$PA_LIB" /tmp/appimage-libs/libportaudio.so.2
  patchelf --set-soname libportaudio.so.2 /tmp/appimage-libs/libportaudio.so.2
  cp -L /lib/x86_64-linux-gnu/libasound.so.2 /tmp/appimage-libs/libasound.so.2
  ldd /tmp/appimage-libs/libportaudio.so.2

  PYTHON_BIN="uv run --no-sync python"
  APPIMAGE_LIBS_DIR="/tmp/appimage-libs"
fi

$PYTHON_BIN scripts/build_nuitka.py --output-dir=/tmp/nuitka

DIST_DIR="/tmp/nuitka/main.dist"

QT_QPA_PLATFORM=offscreen "$DIST_DIR/bakbak" --version
QT_QPA_PLATFORM=offscreen "$DIST_DIR/bakbak" --self-test

mkdir -p /out
rm -rf /out/main.dist
cp -a "$DIST_DIR" /out/main.dist

bash /work/packaging/linux/package_from_dist.sh /out/main.dist /work /out "$APPIMAGE_LIBS_DIR"
