#!/bin/bash
# Render the share story to PNG slides + share card, and copy the private report. Usage: render.sh <run-folder>
set -e; R="${1:-$HOME/claude-code-wrapped}"; T="$(cd "$(dirname "$0")/../templates" && pwd)"
cp "$T/story.html" "$T/report.html" "$R/"; mkdir -p "$R/vendor"; cp "$T/vendor/"*.js "$R/vendor/"
[ -f "$R/wrapped-share-notes.js" ] || echo "window.WRAPPED_NOTES={};" > "$R/wrapped-share-notes.js"
[ -f "$R/wrapped-notes.js" ] || echo "window.WRAPPED_NOTES={};" > "$R/wrapped-notes.js"
C=""
for x in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "/Applications/Chromium.app/Contents/MacOS/Chromium" "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"; do [ -x "$x" ] && C="$x" && break; done
[ -n "$C" ] || C=$(command -v google-chrome || command -v google-chrome-stable || command -v chromium || command -v chromium-browser || true)
[ -n "$C" ] || { echo "No Chrome, Chromium, Brave or Edge found. Install Google Chrome, or just open $R/story.html in any browser."; exit 1; }
mkdir -p "$R/slides"; n=$(grep -c "^// [0-9]* " "$R/story.html"); h=$(python3 -c "import re,sys;t=open(sys.argv[1]).read();m=re.search(r'hide:\\s*\\[([^\\]]*)\\]',t);print(len(re.findall(r'[\\w0-9]+',m.group(1))) if m else 0)" "$R/wrapped-share-notes.js"); n=$((n-h))
for k in $(seq 0 $((n-1))); do nice -n 10 "$C" --headless=new --disable-gpu --hide-scrollbars --window-size=540,960 --force-device-scale-factor=2 --virtual-time-budget=4000 --screenshot="$R/slides/slide$(printf %02d $k).png" "file://$R/story.html?still#$k" >/dev/null 2>&1; done
cp "$R/slides/slide$(printf %02d $((n-1))).png" "$R/share-card.png"
echo "rendered $n slides to $R"
