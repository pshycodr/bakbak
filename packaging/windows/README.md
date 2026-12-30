# Windows Packaging and Local Testing

BakBak builds Windows binaries (`x86_64`) on GitHub Actions (`windows-latest`) because Nuitka cannot cross-compile Windows `.exe` bundles from Linux.

## Building in CI

Run the manual workflow **Build Windows (Beta)** (`.github/workflows/build-windows.yml`) from GitHub Actions. It produces:

- `bakbak-<version>-windows-x86_64-setup.exe`: per-user Inno Setup installer (`%LOCALAPPDATA%\Programs\BakBak`, no UAC prompt)
- `bakbak-<version>-windows-x86_64-portable.zip`: portable standalone folder
- `SHA256SUMS`: checksums for both artifacts

## Local Resource-Capped VM Testing (Docker + KVM)

On a 16 GB RAM Linux host, always cap VM CPU and RAM and store the virtual disk on SSD (never in RAM-backed `/tmp`):

```bash
mkdir -p "$HOME/.cache/bakbak-win-vm" "$PWD/out/windows"

docker run -d --name bakbak-win-test \
  --cpus=4 \
  --memory=6g \
  --device=/dev/kvm \
  --device=/dev/net/tun \
  --cap-add NET_ADMIN \
  -p 127.0.0.1:8006:8006 \
  -e VERSION="11" \
  -e RAM_SIZE="5G" \
  -e CPU_CORES="4" \
  -e DISK_SIZE="32G" \
  -v "$HOME/.cache/bakbak-win-vm:/storage" \
  -v "$PWD/out/windows:/shared:ro" \
  dockurr/windows
```

Note: keep `RAM_SIZE` slightly below `--memory` (for example `5G` inside `--memory=6g`) so QEMU overhead never triggers an OOM kill inside the container.

Open `http://127.0.0.1:8006` in your browser to interact with the VM desktop. Artifacts are available inside Windows under the shared folder.

### Cleanup (Reclaims 100% of RAM and Disk)

```bash
docker stop bakbak-win-test && docker rm bakbak-win-test
docker rmi dockurr/windows
rm -rf "$HOME/.cache/bakbak-win-vm"
```

If building Nuitka locally inside any container or workstation, also cap build parallelism:

```bash
BAKBAK_NUITKA_JOBS=2 uv run python scripts/build_nuitka.py --output-dir dist/nuitka
```

## Manual QA Checklist

1. Per-user install runs without a UAC elevation prompt and installs to `%LOCALAPPDATA%\Programs\BakBak`.
2. Onboarding wizard opens cleanly and uses the native Windows folder picker.
3. Tray icon, Settings window, and floating pill render cleanly at 100%, 125%, and 150% Windows scaling without stealing focus.
4. Push-to-talk, `double_last_key` hands-free, dedicated hands-free toggle, and `Esc` cancel work across apps (note: standard-user `SendInput` cannot paste into elevated Admin windows; text still copies to clipboard).
5. Start at login toggle adds and removes `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\BakBak`.
6. Upgrading preserves config and downloaded models.
7. Uninstalling removes binaries and shortcuts without deleting user config or models.
8. Extracting and running `portable.zip` from a path containing spaces works cleanly.

## VM Limitations

Test with beta testers on physical hardware for real microphones/WASAPI/Bluetooth headsets, NVIDIA CUDA GPUs, and Defender/SmartScreen prompts.
