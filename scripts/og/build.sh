#!/bin/sh
# Render web/public/og.png (1200x630 share image). Needs node (mise) and chromium.
set -e
cd "$(dirname "$0")/../../web"
~/.local/bin/mise exec node@22 -- node ../scripts/og/map.mjs 330 560 ../scripts/og/map.svg
cd ../scripts/og
python3 -m http.server 8790 >/dev/null 2>&1 & PID=$!
sleep 1
chromium --headless --disable-gpu --hide-scrollbars --window-size=1200,630 --virtual-time-budget=15000 \
  --screenshot="$PWD/../../web/public/og.png" http://localhost:8790/og.html 2>/dev/null || true
kill $PID
rm -f map.svg
