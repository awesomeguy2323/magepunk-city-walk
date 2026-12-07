#!/usr/bin/env bash
# Builds the whole video. Safe to re-run: finished frames are skipped.
set -euo pipefail
cd "$(dirname "$0")"

[ -f build/cl_hi.exr ] || python src/clouds.py
python src/main.py frames=1-390 res=2560x1440 spp=72 skip=1
python src/grade.py
python src/audio.py

ffmpeg -y -framerate 30 -i build/graded/%04d.png -i build/audio.wav \
  -map 0:v -map 1:a \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset slow -b:v 30M -maxrate 45M -bufsize 60M \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:a aac -b:a 256k -map_metadata -1 -fflags +bitexact -flags:v +bitexact \
  -movflags +faststart -t 13 build/city_walk.mp4
