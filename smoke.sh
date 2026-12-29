#!/usr/bin/env bash
set -euo pipefail
cd "$HOME"
hermes-light-canary --no-sandbox --disable-gpu --disable-dev-shm-usage --ozone-platform=x11 >app.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in {1..45}; do
  if ! kill -0 "$pid"; then cat app.log; exit 1; fi
  if xwininfo -root -tree | grep -Ei 'hermes.*[6-9][0-9]{2}x|hermes.*[1-9][0-9]{3}x'; then break; fi
  sleep 1
done
sleep 12
kill -0 "$pid"
xwininfo -root -tree
python - <<'PY'
from PIL import ImageGrab
im = ImageGrab.grab(xdisplay='').convert('RGB')
b = im.getbbox()
assert b and b[2]-b[0] > 400 and b[3]-b[1] > 250, 'no visible window'
im = im.crop(b)
colors = sorted(im.getcolors(16777216), reverse=True)
assert len(colors)>60 and sum(n for n,c in colors[3:])>1500, 'blank frame'
im.save('window.webp',quality=84)
PY
