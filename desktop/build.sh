#!/usr/bin/env bash
# Build the PaperScroll desktop app on Linux or macOS (Windows: build-windows.ps1).
#   Linux:  dist/PaperScroll-<version>-linux-x86_64.tar.gz   (folder with PaperScroll + install.sh)
#   macOS:  dist/PaperScroll-<version>-macos.zip              (PaperScroll.app)
# Needs uv (https://docs.astral.sh/uv/) and an internet connection the first time.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' server/paperscroll/__init__.py)"
echo "PaperScroll desktop $VERSION ($(uname -s))"

PY=desktop/.venv/bin/python
[ -x "$PY" ] || uv venv desktop/.venv --python 3.12
if [ "$(uname -s)" = "Darwin" ]; then
  GUI=(pywebview)                                   # pulls in pyobjc (WKWebView)
else
  GUI=("pywebview[qt]" PyQt6 PyQt6-WebEngine python-xlib)   # Qt WebEngine window, X11 tray
fi
uv pip install --python "$PY" -r server/pyproject.toml "pystray>=0.19" "pillow>=10" "pyinstaller>=6.10" "${GUI[@]}"

desktop/.venv/bin/pyinstaller desktop/paperscroll.spec --noconfirm --distpath dist/desktop --workpath dist/desktop-build

if [ "$(uname -s)" = "Darwin" ]; then
  (cd dist/desktop && ditto -c -k --keepParent PaperScroll.app "../PaperScroll-$VERSION-macos.zip")
  echo "dist/PaperScroll-$VERSION-macos.zip"
else
  cp desktop/linux-install.sh dist/desktop/PaperScroll/install.sh
  chmod +x dist/desktop/PaperScroll/install.sh dist/desktop/PaperScroll/PaperScroll
  tar -C dist/desktop -czf "dist/PaperScroll-$VERSION-linux-x86_64.tar.gz" PaperScroll
  echo "dist/PaperScroll-$VERSION-linux-x86_64.tar.gz"
fi
