#!/usr/bin/env bash
# Install PaperScroll for the current user: copies this folder to ~/.local/share/paperscroll-app, adds a menu entry
# and starts it. Uninstall: ./install.sh --uninstall (your library in ~/.local/share/paperscroll is kept).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/paperscroll-app"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ENTRY="$APPS/paperscroll.desktop"

if [ "${1:-}" = "--uninstall" ]; then
  pkill -f "$DEST/PaperScroll" 2>/dev/null || true
  rm -rf "$DEST" "$ENTRY" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/paperscroll.desktop"
  echo "PaperScroll removed (library kept in ${XDG_DATA_HOME:-$HOME/.local/share}/paperscroll)"
  exit 0
fi

pkill -f "$DEST/PaperScroll" 2>/dev/null || true
mkdir -p "$DEST" "$APPS"
cp -a "$HERE/." "$DEST/"
cat > "$ENTRY" <<EOF
[Desktop Entry]
Type=Application
Name=PaperScroll
Comment=Scroll new arXiv papers like short videos
Exec="$DEST/PaperScroll"
Icon=$DEST/_internal/desktop/icon.png
Categories=Education;Science;
Terminal=false
EOF
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" || true
echo "Installed to $DEST; PaperScroll is in your applications menu."
nohup "$DEST/PaperScroll" >/dev/null 2>&1 &
