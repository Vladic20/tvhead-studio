---
name: anime-ink
description: Code-drawn TV-anime shorts — every frame is painted by Python (numpy, pycairo, OpenCV, Pillow), no image models, no stock art. Inked cels with pressure-tapered lines, flat cel shading + rim light, screentone and hatch, 2.5-D faces and authored key poses, smears, speed and focus lines, black/white and red impact frames, cracks, shards, shock rings, camera shake, bloom, halation, grain and split-tone grade. Original cast included (hooded hero, streamer from behind, the Klip mascot), plates (night room, MOBA-style minimap, film tape, ink sea), captions and CTA. Also a Blender 3-D library (`blender/`: VRM cast, 26 locations, props, VFX, cameras, fight animation, looks, licensed models, audio catalog). Use for "anime reel / аниме-ролик / опенинг / impact / манга-стиль / Dota-аниме / нарисуй кодом".
---

# anime-ink — idea → code-drawn anime mp4

Same rules in `AGENTS.md` (for Codex, ChatGPT agents, Cursor and any agent that reads AGENTS.md). This file is the Claude entry.
`${CLAUDE_SKILL_DIR}` = this folder. Engine: `engine/` (`ak` = anime ink kit, `film/` = one film).

## 0. Setup (once)
```bash
bash ${CLAUDE_SKILL_DIR}/scripts/setup.sh          # venv ~/.venvs/anime-ink + OFL fonts
PY=~/.venvs/anime-ink/bin/python; cd ${CLAUDE_SKILL_DIR}/engine
```
Copy `engine/` to the project folder for a new film (`cp -r engine ~/Desktop/MOTION/<slug>`), never edit the template in place.

## 1. Brief → storyboard (send before building)
- 30–40 s, 1080×1920, 24 fps. 6–9 story beats, one narration line each (`film/lines.json`). Table: # | line | picture | main motion.
- Each beat has ONE through-object (the number, the eyes, the gold card, the mascot).
- Plan the peak: charge → hit (1–2 impact frames) → follow-through (shake, shards, title slam) → hold 0.5 s.

## 2. Build in 3-D, draw like anime (`film/<name>.py`, template `film/legend.py` + `film/scenes3d.py` + `film/fight3d.py`)
- **Every figure is a 3-D mesh** drawn as a cel: `hero3d.char` (fighters, poses + `seq`), `props3d.streamer`, `props3d.klip`, phones, rooms, tables. Screens, cards, maps and UI are textured quads (`props3d.quad` + `compose`), so the camera can orbit them.
- **Anime look comes from the shader, not from detail:** hard 2-tone cel + deep tone, ink hatching in shadow (`render(hatch=.42)`), variable-width outline, rim light, projected ground shadows, fog, then `finish` (bloom, grade, grain).
- **Shot density:** a new camera every 0.5–1.2 s → 4–6 set-ups per beat (wide, close face, low, over-shoulder, top-down, orbit, insert on hands/eyes/blade). In close-ups the figure must face the camera (`orbit` yaw = heading + 180).
- **Fights:** per hit two cuts — close anticipation on the attacker's face, then the strike from a new angle; 2–3 *smash frames* on contact (flat colour + focus lines, thick outline), blade trail from the real blade path, shards + shock ring, enemy stagger → fall, kill feed.
- **Slow motion** on one key hit: remap output frames to action frames (`legend.SLOW` → `np.interp`, ¼ speed around contact), give the slow part its own slow orbit camera, after-images of the hero (2 ghost renders at −0.55/−1.1 action frames), desaturated cool grade, hanging dust, letterbox bars. Keep impact flashes on exactly one output frame. Pass float frames everywhere — `fx` casts seeds to int.
- 2-D overlays (titles, kill feed, captions, focus lines, slashes) go on top of the 3-D frame.
- **More drawings, same fps:** when a film looks sparse, add sub-cuts and key poses (≈50 shots / 30 s, 4 poses per strike), put `face_pass` faces on 3-D medium shots, `ghosts` on dashes, and a bright glow on the final hit. Do not raise fps. See `references/techniques.md` → *Drawing density*.

- **Matching a reference video:** copy its cut list, shot types, palettes and camera moves shot-for-shot with our own characters, and send a side-by-side sheet (reference above, ours below) before rendering. See `references/techniques.md` → *Cut-for-cut remake*.

Second template: `film/hunter.py` (demon-hunter short: 2-D face close-ups from `ak/face2d`, flame sword forms from `ak/breath`, 3-D `hunter`/`demon` in `ak/street3d`). Pick films with `FILM=<module>`.

## 3. Check stills, then render
```bash
$PY film/render.py --sheet                    # middle frame of each shot -> out/sheet.jpg
$PY film/render.py --stills 300,316,350       # any frames, look at every cut and every peak
$PY film/render.py --jobs 6 --out out/film.mp4
bash ${CLAUDE_SKILL_DIR}/scripts/qa.sh out/film.mp4
```
Send the contact sheet to the user before the full render. Typical fixes: mirrored text on a quad (seen from +z → right = −x), a figure seen from the back in a close-up, a prop that reads as something else behind a head, a camera too close for a screen or card (fit width: dist ≥ width / (2·tan(hfov/2)), hfov of 9:16 at fov 40 ≈ 23°), mini figures sunk into a table (`char` grounds feet at `pos.y`), captions over the CTA.

## 4. Voice, music, SFX (after the picture is approved)
Use the voice/music pipeline of `tvhead-video` / `motion-studio` (Fish Audio, generated bed). Re-time `DUR` to the real voice (word timings from Whisper), put SFX on the impact frames (`hit` on each impact, `whoosh` on smears, `riser` under charge), mix to −14 LUFS, mux with ffmpeg.

## Rules
- Never draw franchise characters or copy art/code from fan films; techniques only. Original cast and UI.
- No image generation, no stock images, no traced frames. Fonts: OFL only (setup.sh).
- No empty glow, no random particle explosions, no crossfades: hard cuts with a 2-frame dip; every effect is caused by an action.
- No dead time: something moves in every frame (motes, wind in cloth, scrolling, camera drift).
- Text ≤ 960 px wide, captions Inter 850 with 7 px ink stroke, 2–3 rows at y≈1600–1700, CTA above y 1500.
- Report honestly: what was rendered, what was checked by eye, what was not.

## Blender 3-D pipeline (`blender/`, for high-end anime shorts)
Use this instead of the 2-D engine when the film needs real 3-D characters, locations and camera moves. Full catalog and Windows setup: `blender/README.md`.
- **Setup:** Blender 5.2 + the "VRM format" extension, then `bash blender/fetch_models.sh` (models are downloaded, never committed). Run scripts as `blender -b -P script.py` **without** `--factory-startup` (it disables the VRM extension). A GPU PC is strongly preferred: on CPU a 1080×1920 frame takes minutes.
- **One entry point:** `from ak3 import core as C, library as L, cast` → `C.reset(1080, 1920, 16)`, `L.location('city.neon_street')` (26 sets, return anchors, cameras and lights), `cast.spawn('kaito', pose='slash')` (14 original cast, 6 fight poses), `L.prop('katana')` (43 props), `L.catalog()`.
- **Other modules:** `ak3/fx.py` (28 breath/impact effects), `ak3/cams.py` + `ak3/anim.py` (shots, camera moves, fight combos on twos), `ak3/look.py` (light rigs, grades), `ak3/faces.py` (eyes, skin, hair, expressions).
- **Libraries:** `blender/models.json` (77 licensed models, credit lines), `blender/presets/stories.json` (30 original story templates), `audio/catalog.json` + `audio/fetch_audio.sh` (CC0/CC-BY SFX and music, writes CREDITS.txt), `references/style-bible.md`.
- **Order:** story template → storyboard/contact sheet sent to the user → render → QA (1080×1920, 24 fps, H.264, yuv420p) → voice, SFX and music. Captions stay inside x 120–780, y 288–1248.
