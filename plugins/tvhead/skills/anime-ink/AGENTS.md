# anime-ink — instructions for any coding agent (Codex, ChatGPT, Claude, Cursor, Gemini)

Make short vertical anime-style videos where **every frame is drawn by Python code**. No image models, no stock art, no franchise characters.

## Environment
- `bash scripts/setup.sh` once → venv `~/.venvs/anime-ink`, fonts in `engine/fonts` (OFL, from google/fonts).
- Needs Python ≥ 3.10, ffmpeg, ~6 CPU cores. A 35 s film is 828 frames, ~1–3 s per frame per core.
- `PY=~/.venvs/anime-ink/bin/python`, run everything from `engine/`.

## Workflow (do all steps, in order)
1. **Storyboard first**: 6–9 shots, one narration line each, written to `film/lines.json`; show the table (line | picture | main motion) to the user.
2. **Copy the template** `engine/` to the project folder; write shots in `film/<name>.py` following `film/legend.py`.
2b. **Shot design** (see SKILL.md §2): every figure in 3-D (`hero3d`, `props3d`), screens/cards as textured quads, a new camera every 0.5–1.2 s, two cuts per fight hit + smash frames, one slow-motion hit via a frame remap (`legend.SLOW`) with its own orbit camera, after-images and letterbox.
3. **Stills**: `FILM=<name> $PY film/render.py --sheet` (uses `SHEET` frames of the film module) and `--stills a,b,c` on every cut and peak; open the JPGs, fix problems, send the sheet to the user before the full render.
4. **Render**: `$PY film/render.py --jobs 6 --out out/film.mp4`.
5. **QA**: `bash scripts/qa.sh out/film.mp4` — must be 1080×1920, 24 fps, yuv420p, no frozen stretch > 0.5 s outside of intended holds.
6. **Audio** (if requested): voice → re-time shots to the voice → SFX on impact frames → −14 LUFS mix → mux.

## Engine map (`engine/ak`)
- `core` — colours, noise, easing (`eo, ei, eio, back, spring, seg, keys`), splines (`spl`), pressure ribbons, `Cel` (2× supersampled Cairo layer: `fill, line, stroke, circle, ring, clip, lgrad, rgrad, layer`), compositing (`over, screen, blur, glow, radial`), camera (`cam, layer_cam, affine`).
- `fx` — `shape/outline` (inked fill), `rim, aura, para, tint, cast`, `screentone, hatch`, `focus_lines, speed_lines, radial_streaks`, `shake, smear, zoomblur`, `impact(mode='bw'|'red'|'inv')`, `chroma_split, shock_ring`, `bolt, crack, crack_web, shards, slash, motes, smoke`.
- `chars` — `hero_bust, hero_eyes, hero_figure(pose='crouch'|'leap'|'slash'), streamer, klip(mood='ok'|'joy'|'sad'|'fierce')`.
- `rig` — jointed 2-D skeleton with clothing (cloak with lining and folds, hood or horned helm, pauldron, sash, straps, bracers, boots, blade with glowing edge): `POSES` (stand, ready, dash, leap, wind, follow, land, hero, stagger, walk), `pose_keys(f, [(frame, 'pose'), ...])`, `breathe`, `figure(cx, cy, s, pose, f, d=±1, pal=HERO|ENEMY)`, `lowangle(layer, k)`.
- `bg` — cached plates `plate(name, fn)`: `room, minimap, tape_strip, sea`.
- `face2d` — `bust(style=hunter|streamer|mentor|girl|brute|villain, visor, marks)`, `eye_ecu`; `hand2d` — `hand(pose=open|reach|sign|fist|point|pinch|claw|flat)`; `plates` — painted backdrops (corridor, city_night, blackhole, red_domain, burning, …) and `orb, black_flash, aura_bolts`.
- `face2d` — `bust(cx, cy, sc, f, pal=HUNTER|STREAMER, yaw, pitch, angry, look, mouth_kind, mouth_open, sweat, glow, key, shade, rim)`, `eye_ecu(...)` — detailed anime faces for close-ups.
- `breath` — `flame, ring, embers, rain, splashes` — sword-form fire ribbons and weather.
- `hero3d` — 3-D FK characters: `char(pose, pos, heading, kind='hero'|'enemy'|'hunter'|'demon')`, palettes `HERO, ENEMY, HUNTER3, DEMON`.
- `street3d` — rainy neon street of stream screens: `render(cam, f, alive)`.
- `text` — `text(s, x, y, px, col, face='title'|'mono'|'ui'|'cond'|'wide'|'russo', stroke, scol, shadow, rot, scale)`.
- `g3d` — 3-D toon renderer (numba z-buffer): `Cam, orbit(target, dist, yaw, pitch, fov, roll)`, `Mesh`, `loft, ellipsoid, box, sheet`, materials `M(lit, sh, deep, hi, kind='cel'|'metal'|'skin'|'emit', back)`, `Scene().add(mesh, mats).render(cam, light, kick, fog)` → (RGBA layer, depth) with variable-width ink from silhouette/part/depth/crease, `shadow_mask`, `sample_pano`, `ground`.
- `hero3d` — dressed 3-D characters: `POSES` (stand ready dash wind slash rise overhead chop land hero stagger fall guard), `seq(f, [(frame, pose)…])`, `walk(u)`, `add(pose, root=…)`, `char(pose, pos, heading, kind='hero'|'enemy', vel, wind)` → (mesh, joints); palettes `HERO, ENEMY`. Heading 0 faces +z; `orbit` yaw = heading+180 is a front view.
- `env3d` — dusk battlefield: `backdrop(cam, f, shadow)` (sky panorama + painted ground), `set_pieces(f, layout)` with `PROPS` (pillars, rocks, banners).
- `props3d` — non-fighter 3-D: `quad(cam, corners, img)` textured quads (screens, cards, map) with depth occlusion + `compose(bg, layer, depth, quads)`; `rectC`, `torus`; `streamer(pos, heading, f, nod)` seated in a gaming chair; `room(f)` + `screen_quad(cam, 'main'|'side', img)`; `klip(pos, heading, f, mood, arm, scissors, legs, walk)`; `phone` + `phone_screen`; `sea_backdrop`, `night_pano`, `cell_img`. A quad seen from +z needs right = −x, or the text is mirrored.
- `film/scenes3d.py` — every non-fight shot of the template built on these (room → timer, sleeping chat, map table with mini figures → march → eyes, film strip over the sea, underwater waveform, scissors → phone, CTA with phones and Klip).
- `finish` — `finish(img, f, bloom, grade=(shadow, highlight, amount), grain)` and `to8`.

## Blender 3-D pipeline (`blender/`, for high-end anime shorts)
Use this instead of the 2-D engine when the film needs real 3-D characters, locations and camera moves. Full catalog and Windows setup: `blender/README.md`.
- **Setup:** Blender 5.2 + the "VRM format" extension, then `bash blender/fetch_models.sh` (models are downloaded, never committed). Run scripts as `blender -b -P script.py` **without** `--factory-startup` (it disables the VRM extension). A GPU PC is strongly preferred: on CPU a 1080×1920 frame takes minutes.
- **One entry point:** `from ak3 import core as C, library as L, cast` → `C.reset(1080, 1920, 16)`, `L.location('city.neon_street')` (26 sets, return anchors, cameras and lights), `cast.spawn('kaito', pose='slash')` (14 original cast, 6 fight poses), `L.prop('katana')` (43 props), `L.catalog()`.
- **Other modules:** `ak3/fx.py` (28 breath/impact effects), `ak3/cams.py` + `ak3/anim.py` (shots, camera moves, fight combos on twos), `ak3/look.py` (light rigs, grades), `ak3/faces.py` (eyes, skin, hair, expressions).
- **Libraries:** `blender/models.json` (77 licensed models, credit lines), `blender/presets/stories.json` (30 original story templates), `audio/catalog.json` + `audio/fetch_audio.sh` (CC0/CC-BY SFX and music, writes CREDITS.txt), `references/style-bible.md`.
- **Order:** story template → storyboard/contact sheet sent to the user → render → QA (1080×1920, 24 fps, H.264, yuv420p) → voice, SFX and music. Captions stay inside x 120–780, y 288–1248.

## Quality bar
Read `references/techniques.md`. Every shot: readable silhouette, one through-object, motion every frame, a caused effect on every accent, text inside 960 px.

## Do not
Draw or name franchise characters; copy code or frames from other projects without a licence; use image generation; publish secrets; claim a render or a check you did not run.
