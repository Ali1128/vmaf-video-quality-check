#!/usr/bin/env bash
# Builds a synthetic reference clip and a deliberately damaged transcode of it,
# so the tool can be run end to end without any real media.
set -euo pipefail
out="${1:-samples/clips}"
mkdir -p "$out"

# 24 seconds of moving test pattern with a tone, 24 fps.
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=640x360:rate=24:duration=24" \
  -f lavfi -i "sine=frequency=440:duration=24" \
  -c:v libx264 -crf 12 -pix_fmt yuv420p -c:a aac "$out/reference.mp4"

# The "transcode": fine overall, but heavily blurred from 6s to 9s
# and with a very low bitrate burst from 15s to 17.5s.
ffmpeg -hide_banner -loglevel error -y -i "$out/reference.mp4" \
  -vf "boxblur=enable='between(t,6,9)':luma_radius=6,noise=alls=40:allf=t:enable='between(t,15,17.5)'" \
  -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a copy "$out/candidate.mp4"

echo "Wrote $out/reference.mp4 and $out/candidate.mp4"
