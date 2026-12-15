#!/usr/bin/env bash
set -euo pipefail

DIST_DIR="${1:?usage: package_from_dist.sh <dist-dir> <src-dir> <out-dir>}"
SRC_DIR="${2:?usage: package_from_dist.sh <dist-dir> <src-dir> <out-dir>}"
OUT_DIR="${3:?usage: package_from_dist.sh <dist-dir> <src-dir> <out-dir>}"

VERSION="$(tr -d '[:space:]' < "$DIST_DIR/constants/VERSION")"
mkdir -p "$OUT_DIR"

# 1. Tarball
STAGE_TAR="/tmp/bakbak-${VERSION}-linux-x86_64"
rm -rf "$STAGE_TAR"
mkdir -p "$STAGE_TAR"
cp -a "$DIST_DIR"/. "$STAGE_TAR"/
cp "$SRC_DIR/packaging/linux/bakbak.desktop" "$STAGE_TAR/bakbak.desktop"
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
mkdir -p "$APPDIR/opt/bakbak" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -a "$DIST_DIR"/. "$APPDIR/opt/bakbak/"
cp "$SRC_DIR/packaging/linux/bakbak.desktop" "$APPDIR/bakbak.desktop"
cp "$SRC_DIR/packaging/linux/bakbak.desktop" "$APPDIR/usr/share/applications/bakbak.desktop"
cp "$SRC_DIR/assets/icons/logo-256.png" "$APPDIR/bakbak.png"
cp "$SRC_DIR/assets/icons/logo-256.png" "$APPDIR/usr/share/icons/hicolor/256x256/apps/bakbak.png"
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/usr/bin/env bash
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$HERE/opt/bakbak/bakbak" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

if [ ! -x /tmp/appimagetool ]; then
  curl -LsSf "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage" -o /tmp/appimagetool
  chmod +x /tmp/appimagetool
fi
ARCH=x86_64 /tmp/appimagetool --appimage-extract-and-run "$APPDIR" "$OUT_DIR/BakBak-${VERSION}-x86_64.AppImage"
rm -rf "$APPDIR"

(cd "$OUT_DIR" && sha256sum "bakbak-${VERSION}-linux-x86_64.tar.gz" *.deb *.rpm *.AppImage > SHA256SUMS)
ls -lh "$OUT_DIR"
