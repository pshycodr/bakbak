#!/usr/bin/env bash
set -euo pipefail

PKG_DIR="${1:-dist/linux}"
PKG_DIR_ABS="$(cd "$PKG_DIR" && pwd)"

TARBALL="$(ls "$PKG_DIR_ABS"/bakbak-*-linux-x86_64.tar.gz | head -n1)"
echo "=== Checking tarball license files ==="
TARBALL_LIST="$(tar -tzf "$TARBALL")"
grep -qE '^bakbak-[^/]+/LICENSE$' <<<"$TARBALL_LIST"
grep -qE '^bakbak-[^/]+/THIRD_PARTY_NOTICES$' <<<"$TARBALL_LIST"

echo "=== Testing .deb on Ubuntu 22.04/24.04 and Debian 12/13 ==="
for img in ubuntu:22.04 ubuntu:24.04 debian:12 debian:13; do
  echo "--- Container: $img ---"
  docker run --rm -v "$PKG_DIR_ABS":/pkg:ro "$img" bash -c '
    set -euo pipefail
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    apt-get install -y -qq /pkg/bakbak_*.deb
    test -f /usr/share/licenses/bakbak/LICENSE
    test -f /usr/share/licenses/bakbak/THIRD_PARTY_NOTICES
    bakbak --version
    QT_QPA_PLATFORM=offscreen bakbak --self-test
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqxcb.so | grep "not found" && exit 1 || true
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqwayland.so | grep "not found" && exit 1 || true
    apt-get remove -y -qq bakbak
    hash -r
    test ! -e /usr/bin/bakbak
  '
done

echo "=== Testing .rpm on Fedora 44/45 ==="
for img in fedora:44 fedora:45; do
  echo "--- Container: $img ---"
  docker run --rm -v "$PKG_DIR_ABS":/pkg:ro "$img" bash -c '
    set -euo pipefail
    dnf install -y -q /pkg/bakbak-*.rpm
    test -f /usr/share/licenses/bakbak/LICENSE
    test -f /usr/share/licenses/bakbak/THIRD_PARTY_NOTICES
    bakbak --version
    QT_QPA_PLATFORM=offscreen bakbak --self-test
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqxcb.so | grep "not found" && exit 1 || true
    ldd /opt/bakbak/PySide6/qt-plugins/platforms/libqwayland.so | grep "not found" && exit 1 || true
    dnf remove -y -q bakbak
    hash -r
    test ! -e /usr/bin/bakbak
  '
done

echo "=== Testing .AppImage without host PortAudio ==="
chmod +x "$PKG_DIR_ABS"/BakBak-*-x86_64.AppImage
for img in ubuntu:22.04 ubuntu:24.04 debian:12 debian:13 fedora:44 fedora:45 archlinux:latest; do
  echo "--- Container: $img ---"
  docker run --rm -v "$PKG_DIR_ABS":/pkg:ro "$img" bash -c '
    set -euo pipefail
    if command -v apt-get >/dev/null 2>&1; then
      export DEBIAN_FRONTEND=noninteractive
      apt-get update -qq
      apt-get install -y -qq --no-install-recommends libsndfile1 libgomp1 libglib2.0-0 libgssapi-krb5-2 libgl1 libegl1 libxkbcommon0 libdbus-1-3 libfontconfig1
    elif command -v dnf >/dev/null 2>&1; then
      dnf install -y -q libsndfile libgomp glib2 krb5-libs mesa-libGL mesa-libEGL libxkbcommon dbus-libs fontconfig
    else
      pacman -Syu --noconfirm --needed --disable-download-timeout libsndfile libgomp glib2 krb5 mesa libxkbcommon dbus fontconfig >/dev/null
    fi
    if ldconfig -p | grep -q libportaudio; then echo "host has libportaudio"; exit 1; fi
    APPIMG=$(ls /pkg/BakBak-*-x86_64.AppImage | head -n1)
    "$APPIMG" --appimage-extract-and-run --version
    OUT=$(QT_QPA_PLATFORM=offscreen "$APPIMG" --appimage-extract-and-run --self-test)
    echo "$OUT"
    echo "$OUT" | grep -q "portaudio: .*/opt/bakbak/lib/libportaudio.so.2"
  '
done

echo "=== Checking AppImage license files ==="
docker run --rm -v "$PKG_DIR_ABS":/pkg:ro ubuntu:22.04 bash -c '
  set -euo pipefail
  APPIMG=$(ls /pkg/BakBak-*-x86_64.AppImage | head -n1)
  cd /tmp
  "$APPIMG" --appimage-extract >/dev/null
  test -f /tmp/squashfs-root/usr/share/licenses/bakbak/LICENSE
  test -f /tmp/squashfs-root/usr/share/licenses/bakbak/THIRD_PARTY_NOTICES
'
