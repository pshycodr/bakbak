FROM ubuntu:22.04

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

ENV DEBIAN_FRONTEND=noninteractive
ENV PATH="/root/.local/bin:/root/.cargo/bin:/opt/bakbak-venv/bin:$PATH"
ENV UV_PROJECT_ENVIRONMENT="/opt/bakbak-venv"
ENV CCACHE_DIR="/ccache"

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    ca-certificates curl git build-essential cmake patchelf ccache pkg-config \
    portaudio19-dev libasound2-dev libsndfile1-dev libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 \
    libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xinerama0 \
    libdbus-1-3 libfontconfig1 libwayland-client0 libwayland-cursor0 libwayland-egl1 \
    file desktop-file-utils zstd xz-utils \
  && rm -rf /var/lib/apt/lists/*

RUN curl -LsSf https://astral.sh/uv/install.sh | sh \
  && curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal

ARG PA_VERSION=19.7.0
ARG PA_SHA256=5af29ba58bbdbb7bbcefaaecc77ec8fc413f0db6f4c4e286c40c3e1b83174fa0
RUN set -euo pipefail \
  && curl -LsSf "https://github.com/PortAudio/portaudio/archive/refs/tags/v${PA_VERSION}.tar.gz" -o /tmp/portaudio.tar.gz \
  && echo "${PA_SHA256}  /tmp/portaudio.tar.gz" | sha256sum -c - \
  && tar -xzf /tmp/portaudio.tar.gz -C /tmp \
  && cmake -S "/tmp/portaudio-${PA_VERSION}" -B /tmp/portaudio-build \
    -DCMAKE_BUILD_TYPE=Release -DPA_USE_ALSA=ON -DPA_USE_JACK=OFF \
    -DPA_BUILD_SHARED=ON -DPA_BUILD_STATIC=OFF -DPA_BUILD_TESTS=OFF -DPA_BUILD_EXAMPLES=OFF \
  && cmake --build /tmp/portaudio-build -j"$(nproc)" \
  && mkdir -p /opt/appimage-libs \
  && PA_LIB="$(find /tmp/portaudio-build -name 'libportaudio.so' -type f | head -n1)" \
  && cp "$PA_LIB" /opt/appimage-libs/libportaudio.so.2 \
  && patchelf --set-soname libportaudio.so.2 /opt/appimage-libs/libportaudio.so.2 \
  && cp -L /lib/x86_64-linux-gnu/libasound.so.2 /opt/appimage-libs/libasound.so.2 \
  && rm -rf "/tmp/portaudio-${PA_VERSION}" /tmp/portaudio-build /tmp/portaudio.tar.gz

ARG NFPM_VER=2.41.3
RUN curl -LsSf "https://github.com/goreleaser/nfpm/releases/download/v${NFPM_VER}/nfpm_${NFPM_VER}_Linux_x86_64.tar.gz" \
    | tar -C /usr/local/bin -xzf - nfpm \
  && curl -LsSf "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage" \
    -o /usr/local/bin/appimagetool \
  && chmod +x /usr/local/bin/appimagetool

WORKDIR /opt/bakbak-deps
COPY pyproject.toml uv.lock .python-version README.md LICENSE ./
RUN mkdir -p src/bakbak && touch src/bakbak/__init__.py

RUN set -euo pipefail \
  && export CMAKE_BUILD_PARALLEL_LEVEL="$(nproc)" \
  && export CARGO_BUILD_JOBS="$(nproc)" \
  && uv sync --frozen --no-dev \
  && uv pip install --python /opt/bakbak-venv/bin/python "nuitka>=4.4.3" \
  && CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON" \
    FORCE_CMAKE=1 \
    uv pip install --python /opt/bakbak-venv/bin/python --no-cache \
      --reinstall-package llama-cpp-python --no-binary llama-cpp-python "llama-cpp-python==0.3.38" \
  && /opt/bakbak-venv/bin/python -c "import llama_cpp; print('LLAMA_SYS:', llama_cpp.llama_print_system_info().decode())" \
  && rm -rf /root/.cache/uv /opt/bakbak-deps

WORKDIR /work
