#!/usr/bin/env bash
# concat shot clips -> hold last frame -> burn subtitles -> mux mix.wav
set -e
F=${F:-~/repos/tvhead-studio/plugins/tvhead/skills/anime-ink/blender/out/film}; M=~/mh_mix
cd "$F"; : > list.txt; for n in $(seq -w 1 25); do echo "file 's$n.mp4'" >> list.txt; done
ffmpeg -y -v error -f concat -safe 0 -i list.txt -c copy picture.mp4
cp "$M/subs.ass" subs.ass
ffmpeg -y -v error -i picture.mp4 -i "$M/mix.wav" -filter_complex "[0:v]tpad=stop_mode=clone:stop_duration=1.5,ass=subs.ass,format=yuv420p[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 16 -r 24 -c:a aac -b:a 256k -t 41.5 -movflags +faststart moment_hunter.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,pix_fmt:format=duration -of compact moment_hunter.mp4
