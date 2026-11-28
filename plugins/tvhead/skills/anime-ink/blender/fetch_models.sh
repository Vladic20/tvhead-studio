#!/usr/bin/env bash
# Downloads CC0 VRoid anime base models into blender/vrm/ (not stored in git).
set -e
cd "$(dirname "$0")"; mkdir -p vrm; cd vrm
OGA=https://opengameart.org/sites/default/files
for z in base_male base_female hairsample_male hairsample_female sakurada_fumiriya; do
  [ -f "$z.zip" ] || curl -sL -o "$z.zip" "$OGA/$z.zip"
  unzip -o -q "$z.zip" -d "$z"
done
cp base_male/Base_Male.vrm basemale.vrm; cp base_female/Base_Female.vrm basefemale.vrm
cp hairsample_male/HairSample_Male.vrm hairmale.vrm; cp hairsample_female/HairSample_Female.vrm hairfemale.vrm
cp "sakurada_fumiriya/Sakurada Fumiriya.vrm" fumiriya.vrm
GH=https://github.com/Cookieboty/companion-desk-models/releases/download
for n in darkness-shibu sendagaya-shino vita default-character vivi victoria-rubin; do
  [ -f "$n.vrm" ] || curl -sL -o "$n.vrm" "$GH/$n-v1.0.0/$n.vrm"
done
ls -la *.vrm
