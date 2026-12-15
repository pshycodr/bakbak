#!/usr/bin/env bash
set -euo pipefail

PKG_DIR="${1:-dist/linux}"
PKG_DIR_ABS="$(cd "$PKG_DIR" && pwd)"

echo "=== Testing .deb on ubuntu:22.04 and ubuntu:24.04 ==="
for img in ubuntu:22.04 ubuntu:24.04 debian:12 debian:trixie; do
  echo "--- Container: $img ---"
  docker run --rm -v "$PKG_DIR_ABS":/pkg:ro "$img" bash -c '
    set -euo pipefail
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    apt-get install -y -qq /pkg/bakbak_*.deb
    bakbak --version
    QT_QPA_PLATFORM=offscreen bakbak --self-test
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqxcb.so | grep "not found" && exit 1 || true
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqwayland.so | grep "not found" && exit 1 || true
    apt-get remove -y -qq bakbak
    hash -r
    test ! -e /usr/bin/bakbak
  '
done

echo "=== Testing .rpm on fedora:40 and fedora:42 ==="
for img in fedora:40 fedora:42; do
  echo "--- Container: $img ---"
  docker run --rm -v "$PKG_DIR_ABS":/pkg:ro "$img" bash -c '
    set -euo pipefail
    dnf install -y -q /pkg/bakbak-*.rpm
    bakbak --version
    QT_QPA_PLATFORM=offscreen bakbak --self-test
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqxcb.so | grep "not found" && exit 1 || true
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqwayland.so | grep "not found" && exit 1 || true
    dnf remove -y -q bakbak
    hash -r
    test ! -e /usr/bin/bakbak
  '
done

echo "=== Testing .AppImage (--appimage-extract-and-run) on ubuntu:22.04 ==="
docker run --rm -v "$PKG_DIR_ABS":/pkg:ro ubuntu:22.04 bash -c '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq libportaudio2 libsndfile1 libgomp1 libglib2.0-0 libgssapi-krb5-2 libgl1 libegl1 libxkbcommon0 libdbus-1-3 libfontconfig1
  APPIMG=$(ls /pkg/BakBak-*-x86_64.AppImage | head -n1)
  "$APPIMG" --appimage-extract-and-run --version
  QT_QPA_PLATFORM=offscreen "$APPIMG" --appimage-extract-and-run --self-test
'
