#!/usr/bin/env bash
# Build, test and publish one AUR package. Runs as root in an Arch container.
#   aur_publish.sh build <package> [release-tag]
#   aur_publish.sh push  <package>
set -euo pipefail

action="${1:?action}"
pkg="${2:?package}"
tag="${3:-}"
home=/home/builder
aur_url="${AUR_URL:-ssh://aur@aur.archlinux.org}"
release_url="https://github.com/${GITHUB_REPOSITORY:-}/releases/download"

die() {
  echo "::error::$*"
  exit 1
}

ensure_builder() {
  id builder >/dev/null 2>&1 && return
  useradd -m builder
  echo "builder ALL=(ALL) NOPASSWD: ALL" >/etc/sudoers.d/builder
}

build() {
  local version=""
  if [ -n "$tag" ]; then
    [[ "$tag" =~ ^v[0-9]+(\.[0-9]+)*$ ]] || die "Invalid release tag: $tag"
    version="${tag#v}"
    local expected
    expected="$(python -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')"
    [ "$version" = "$expected" ] || die "Tag $tag does not match pyproject.toml version $expected"
  fi

  ensure_builder
  install -d -o builder -g builder "$home/build"
  install -m 644 -o builder -g builder -t "$home/build" \
    "packaging/aur/$pkg/PKGBUILD" "packaging/aur/$pkg/bakbak.install"

  sudo -H -u builder env PKG="$pkg" VERSION="$version" RELEASE_URL="$release_url" bash <<'BUILD'
set -euo pipefail
cd "$HOME/build"

if [ -n "$VERSION" ]; then
  sed -i "s/^pkgver=.*/pkgver=$VERSION/; s/^pkgrel=.*/pkgrel=1/" PKGBUILD
  updpkgsums
fi

if [ "$PKG" = "bakbak-bin" ]; then
  name="bakbak-$VERSION-linux-x86_64.tar.gz"
  sum="$(curl -fsSL "$RELEASE_URL/v$VERSION/SHA256SUMS" | awk -v n="$name" '$2 == n { print $1 }')"
  if [ -z "$sum" ] || ! grep -qF "$sum" PKGBUILD; then
    echo "::error::$name does not match the release SHA256SUMS"
    exit 1
  fi
fi

makepkg -s --noconfirm
mapfile -t files < <(makepkg --packagelist | grep -v -- '-debug-')
sudo pacman -U --noconfirm "${files[@]}"
QT_QPA_PLATFORM=offscreen bakbak --version
QT_QPA_PLATFORM=offscreen bakbak --self-test
sudo pacman -R --noconfirm "$PKG"
makepkg --printsrcinfo >.SRCINFO
BUILD
}

push() {
  [ -n "${AUR_SSH_PRIVATE_KEY:-}" ] || die "AUR_SSH_PRIVATE_KEY is not configured"
  [ -n "${AUR_KNOWN_HOSTS:-}" ] || die "AUR_KNOWN_HOSTS is not configured"

  ensure_builder
  local ssh_dir="$home/.ssh"
  install -d -m 700 -o builder -g builder "$ssh_dir"
  (umask 077 && printf '%s\n' "$AUR_SSH_PRIVATE_KEY" >"$ssh_dir/aur")
  printf '%s\n' "$AUR_KNOWN_HOSTS" >"$ssh_dir/known_hosts"

  # Official aur.archlinux.org host key fingerprints (ECDSA, RSA, Ed25519).
  local found=0 fingerprint
  while read -r _ fingerprint _; do
    case "$fingerprint" in
      SHA256:uTa/0PndEgPZTf76e1DFqXKJEXKsn7m9ivhLQtzGOCI) found=1 ;;
      SHA256:5s5cIyReIfNNVGRFdDbe3hdYiI5OelHGpw2rOUud3Q8) found=1 ;;
      SHA256:RFzBCUItH9LZS0cKB5UE6ceAYhBD5C8GeOBip8Z11+4) found=1 ;;
      *) die "AUR_KNOWN_HOSTS has an unexpected key for aur.archlinux.org" ;;
    esac
  done < <(ssh-keygen -F aur.archlinux.org -f "$ssh_dir/known_hosts" | grep -v '^#' | ssh-keygen -lf -)
  [ "$found" -eq 1 ] || die "AUR_KNOWN_HOSTS has no key for aur.archlinux.org"

  printf '%s\n' "Host aur.archlinux.org" "  User aur" "  IdentityFile ~/.ssh/aur" \
    "  IdentitiesOnly yes" "  StrictHostKeyChecking yes" >"$ssh_dir/config"
  chown -R builder:builder "$ssh_dir"

  sudo -H -u builder env PKG="$pkg" AUR_URL="$aur_url" bash <<'PUSH'
set -euo pipefail
cd "$HOME"
# A package that does not exist yet clones as an empty repository.
# The first push to master creates it.
git clone "$AUR_URL/$PKG.git" aur
cp build/PKGBUILD build/.SRCINFO build/bakbak.install aur/
cd aur
git add PKGBUILD .SRCINFO bakbak.install
if git diff --cached --quiet; then
  echo "No AUR changes for $PKG"
  exit 0
fi
version="$(awk '$1 == "pkgver" { print $3; exit }' .SRCINFO)"
git -c user.name="BakBak Release Bot" \
  -c user.email="bakbak-release-bot@users.noreply.github.com" \
  commit -m "Update to $version"
git push origin HEAD:master
PUSH
}

case "$action" in
  build) build ;;
  push) push ;;
  *) die "Unknown action: $action" ;;
esac
