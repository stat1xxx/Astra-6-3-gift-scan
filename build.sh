#!/usr/bin/env bash
# Render the split-screen video, optionally lay a track under it.
# Usage: ./build.sh walmart_electronics.mp4 bestbuy_ps5.mp4 [track.m4a start_seconds]
set -euo pipefail
export WALMART_CLIP="$1" BESTBUY_CLIP="$2"
python3 render.py render.mp4
if [ $# -ge 3 ]; then
  # put the track's first big hit at 3.4 s, where the first item is locked
  ffmpeg -v error -y -i render.mp4 -ss "${4:-0}" -t 23.2 -i "$3" -map 0:v -map 1:a -c:v copy \
    -af "volume=-2dB,alimiter=limit=0.85,afade=t=in:st=0:d=0.3,afade=t=out:st=22.0:d=1.2" \
    -c:a aac -b:a 192k -shortest -movflags +faststart astra_6_3_gift_scan.mp4
  rm render.mp4
else
  mv render.mp4 astra_6_3_gift_scan.mp4
fi
echo "done: astra_6_3_gift_scan.mp4"
