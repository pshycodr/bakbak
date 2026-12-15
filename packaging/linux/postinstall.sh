#!/bin/sh
cat <<'EOF'
BakBak installed.
For global push-to-talk hotkeys on Linux (evdev), your user must be in the 'input' group:
  sudo usermod -aG input "$USER"
Log out and back in for the group change to take effect.
EOF
