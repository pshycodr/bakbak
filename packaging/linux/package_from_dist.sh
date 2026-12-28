#!/usr/bin/env bash
set -euo pipefail

DIST_DIR="${1:?usage: package_from_dist.sh <dist-dir> <src-dir> <out-dir> [appimage-libs-dir]}"
SRC_DIR="${2:?usage: package_from_dist.sh <dist-dir> <src-dir> <out-dir> [appimage-libs-dir]}"
OUT_DIR="${3:?usage: package_from_dist.sh <dist-dir> <src-dir> <out-dir> [appimage-libs-dir]}"
APPIMAGE_LIBS_DIR="${4:-/tmp/appimage-libs}"

VERSION="$(tr -d '[:space:]' < "$DIST_DIR/constants/VERSION")"
mkdir -p "$OUT_DIR"

# 1. Tarball
STAGE_TAR="/tmp/bakbak-${VERSION}-linux-x86_64"
rm -rf "$STAGE_TAR"
mkdir -p "$STAGE_TAR"
cp -a "$DIST_DIR"/. "$STAGE_TAR"/
cp "$SRC_DIR/packaging/linux/bakbak.desktop" "$STAGE_TAR/bakbak.desktop"
cp "$SRC_DIR/LICENSE" "$STAGE_TAR/LICENSE"
cp "$SRC_DIR/THIRD_PARTY_NOTICES" "$STAGE_TAR/THIRD_PARTY_NOTICES"
tar -C /tmp -czf "$OUT_DIR/bakbak-${VERSION}-linux-x86_64.tar.gz" "bakbak-${VERSION}-linux-x86_64"
rm -rf "$STAGE_TAR"

# 2. nFPM (.deb and .rpm)
if ! command -v nfpm >/dev/null 2>&1; then
  NFPM_VER="2.41.3"
  curl -LsSf "https://github.com/goreleaser/nfpm/releases/download/v${NFPM_VER}/nfpm_${NFPM_VER}_Linux_x86_64.tar.gz" | tar -C /usr/local/bin -xzf - nfpm
fi

RENDERED_NFPM="/tmp/nfpm.rendered.yaml"
sed \
  -e "s|\${BAKBAK_VERSION}|${VERSION}|g" \
  -e "s|\${BAKBAK_DIST_DIR}|${DIST_DIR}|g" \
  -e "s|\${BAKBAK_SRC_DIR}|${SRC_DIR}|g" \
  "$SRC_DIR/packaging/linux/nfpm.yaml" > "$RENDERED_NFPM"

nfpm package --config "$RENDERED_NFPM" --packager deb --target "$OUT_DIR/"
nfpm package --config "$RENDERED_NFPM" --packager rpm --target "$OUT_DIR/"

# 3. AppImage
APPDIR="/tmp/BakBak.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/opt/bakbak/lib" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -a "$DIST_DIR"/. "$APPDIR/opt/bakbak/"
for lib in libportaudio.so.2 libasound.so.2; do
  if [ ! -f "$APPIMAGE_LIBS_DIR/$lib" ]; then
    echo "ERROR: missing AppImage library $APPIMAGE_LIBS_DIR/$lib (run build_in_ubuntu.sh first)" >&2
    exit 1
  fi
  cp "$APPIMAGE_LIBS_DIR/$lib" "$APPDIR/opt/bakbak/lib/$lib"
done
cp "$SRC_DIR/packaging/linux/bakbak.desktop" "$APPDIR/bakbak.desktop"
cp "$SRC_DIR/packaging/linux/bakbak.desktop" "$APPDIR/usr/share/applications/bakbak.desktop"
cp "$SRC_DIR/assets/icons/logo-256.png" "$APPDIR/bakbak.png"
cp "$SRC_DIR/assets/icons/logo-256.png" "$APPDIR/usr/share/icons/hicolor/256x256/apps/bakbak.png"
mkdir -p "$APPDIR/usr/share/licenses/bakbak"
cp "$SRC_DIR/LICENSE" "$APPDIR/usr/share/licenses/bakbak/LICENSE"
cp "$SRC_DIR/THIRD_PARTY_NOTICES" "$APPDIR/usr/share/licenses/bakbak/THIRD_PARTY_NOTICES"
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/usr/bin/env bash
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$HERE/opt/bakbak/bakbak" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

if command -v appimagetool >/dev/null 2>&1; then
  APPIMAGETOOL="$(command -v appimagetool)"
else
  if [ ! -x /tmp/appimagetool ]; then
    curl -LsSf "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage" -o /tmp/appimagetool
    chmod +x /tmp/appimagetool
  fi
  APPIMAGETOOL="/tmp/appimagetool"
fi
ARCH=x86_64 "$APPIMAGETOOL" --appimage-extract-and-run "$APPDIR" "$OUT_DIR/BakBak-${VERSION}-x86_64.AppImage"
rm -rf "$APPDIR"

(cd "$OUT_DIR" && sha256sum "bakbak-${VERSION}-linux-x86_64.tar.gz" *.deb *.rpm *.AppImage > SHA256SUMS)
ls -lh "$OUT_DIR"
