#!/usr/bin/env bash
# QA for a rendered film: size, fps, duration, streams, frozen stretches, contact sheet of 12 frames.
set -euo pipefail
F="$1"; OUT="${2:-$(dirname "$F")}"
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt -show_entries format=duration -of compact "$F"
echo "--- frozen stretches > 0.5 s (none listed = ok)"
ffmpeg -hide_banner -nostats -i "$F" -vf freezedetect=n=0.002:d=0.5 -map 0:v -f null - 2>&1 | grep -E "freeze_(start|duration)" || true
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F")
ffmpeg -v error -y -i "$F" -vf "fps=12/$D,scale=270:-1,tile=6x2" -frames:v 1 "$OUT/qa-sheet.jpg" && echo "sheet: $OUT/qa-sheet.jpg"
