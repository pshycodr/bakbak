# Installing BakBak on Linux

BakBak is an offline push-to-talk voice dictation app. Linux packages are
built for x86_64. Releases provide a tarball, a `.deb`, an `.rpm`, an AppImage
and a `SHA256SUMS` file.

## Verify downloads

```sh
sha256sum -c SHA256SUMS
```

## AppImage

The AppImage is self-contained: it bundles Python, Qt, and its own ALSA-only
PortAudio (`libportaudio.so.2`) with an ALSA fallback. A host PortAudio
installation is not required.

```sh
chmod +x BakBak-*.AppImage
./BakBak-*.AppImage
```

To install it for your user:

```sh
mkdir -p ~/.local/bin
install -Dm755 BakBak-*.AppImage ~/.local/bin/BakBak.AppImage
```

The AppImage still needs a few host desktop/audio libraries (for example
`libsndfile`, `libgomp`, `libgl1`/`libegl1`, `libxkbcommon0`, `libdbus-1-3`,
`libfontconfig1`, and their Wayland/X11 dependencies).

## Debian / Ubuntu (.deb)

```sh
sudo apt install ./bakbak_*.deb
```

## Fedora / RPM (.rpm)

```sh
sudo dnf install ./bakbak-*.rpm
```

## Tarball

The tarball contains the compiled application, `bakbak.desktop`, `LICENSE` and
`THIRD_PARTY_NOTICES`:

```sh
tar -xzf bakbak-*-linux-x86_64.tar.gz
cd bakbak-*-linux-x86_64
./bakbak --version
./bakbak --settings
```

Runtime libraries required by the tarball are the same as for the `.deb`/`.rpm`
packages (PortAudio, libsndfile, Qt/X11/Wayland runtime libraries, and the
clipboard/paste tools `wl-clipboard`, `xclip`, `wtype` and `xdotool`).

## Arch Linux (AUR)

Three AUR package bases are provided:

- `bakbak`: builds from the latest tagged source release.
- `bakbak-bin`: installs the prebuilt release tarball.
- `bakbak-git`: builds from the latest `main` branch.

Install with your preferred AUR helper, for example:

```sh
yay -S bakbak-bin
```

All three install `LICENSE` and `THIRD_PARTY_NOTICES` under
`/usr/share/licenses/`.

## Push-to-talk hotkeys on Linux

BakBak reads global hotkeys through evdev, which needs access to input devices.
Add your user to the `input` group and log out/in:

```sh
sudo usermod -aG input "$USER"
```

Packages print this reminder after installation.

## Wayland note

Global hotkeys use evdev, so they do not depend on the compositor. Automatic
pasting uses `wtype`, `ydotool` or `xdotool` depending on the desktop session
and what is installed; if automatic paste is unavailable in your environment,
BakBak copies the transcript to the clipboard and you can paste it with
`Ctrl+V`.

## Verify an installation

```sh
bakbak --version
QT_QPA_PLATFORM=offscreen bakbak --self-test
```

## Build packages from source

Build all Linux packages in the Ubuntu 22.04 container with one command:

```sh
scripts/build_linux_packages.sh
```

Artifacts are written to `dist/linux/`. Test the built packages in clean
containers (Ubuntu 22.04/24.04, Debian 12/13, Fedora 44/45, AppImage on Arch
among others):

```sh
scripts/test_linux_packages.sh
```
