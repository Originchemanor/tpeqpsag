#!/usr/bin/env bash
# Пересборка шпаргалки: src/source.txt -> index.html -> shpargalki.pdf
set -euo pipefail
cd "$(dirname "$0")"

python3 src/build.py

CHROME="${CHROME:-$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)}"
if [ -n "$CHROME" ]; then
  "$CHROME" --headless=new --no-sandbox --disable-gpu --no-pdf-header-footer \
    --print-to-pdf=shpargalki.pdf "file://$PWD/index.html" || true
  echo "PDF: shpargalki.pdf"
else
  echo "Chrome/Chromium не найден — PDF не собран. Открой index.html и печатай из браузера."
fi
