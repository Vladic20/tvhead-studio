---
name: anime-ink
description: Code-drawn TV-anime shorts — every frame is painted by Python (numpy, pycairo, OpenCV, Pillow), no image models, no stock art. Inked cels with pressure-tapered lines, flat cel shading + rim light, screentone and hatch, 2.5-D faces and authored key poses, smears, speed and focus lines, black/white and red impact frames, cracks, shards, shock rings, camera shake, bloom, halation, grain and split-tone grade. Original cast included (hooded hero, streamer from behind, the Klip mascot), plates (night room, MOBA-style minimap, film tape, ink sea), captions and CTA. Use for "anime reel / аниме-ролик / опенинг / impact / манга-стиль / Dota-аниме / нарисуй кодом".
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
- 30–40 s, 1080×1920, 24 fps (TV anime timing; motion on 2s, impacts on 1s).
- 6–9 shots, one line of narration each (`film/lines.json`). Table: # | line | picture | the one motion that carries the shot.
- Each shot has ONE through-object (the number, the eyes, the gold card, the mascot) — no unrelated cuts.
- Plan the peak: charge (dark, focus lines in) → hit (1–2 impact frames) → follow-through (shake, shards, title slam) → hold 0.5 s.

## 2. Build shots (`film/<name>.py`)
One function per shot `S(f) -> float RGB HxWx3`, `DUR=[...]` in frames, `frame(f)` picks the shot and applies `finish`.
Layer order: plate/background → tone/lines → characters (`chars.*`, then `fx.rim`, `fx.aura`) → FX (slash, crack, shards) → UI/text → camera (`cam`, `affine` with `fx.shake`) → impact → caption → `finish(grade=...)`.
API cheat-sheet in `references/techniques.md`. Full-body action = `ak/rig.py` (key poses + `pose_keys`, clothing, `lowangle`); busts and eyes = `ak/chars.py`. Change the camera angle 2–3 times per shot (wide, close, low, dutch, from behind). Characters are original and built from parts — add new ones in `ak/chars.py` the same way (Cel shapes + outline + shadow clip + rim).

## 3. Check stills, then render
```bash
$PY film/render.py --sheet                    # middle frame of each shot -> out/sheet.jpg
$PY film/render.py --stills 300,316,350       # any frames, look at the peak frames 1 by 1
$PY film/render.py --jobs 6 --out out/film.mp4
bash ${CLAUDE_SKILL_DIR}/scripts/qa.sh out/film.mp4
```
Look at every sheet yourself before the full render. Typical fixes: text wider than 960 px, characters too big (lose shape), dark frames with no readable silhouette, caption overlapping the CTA.

## 4. Voice, music, SFX (after the picture is approved)
Use the voice/music pipeline of `tvhead-video` / `motion-studio` (Fish Audio, generated bed). Re-time `DUR` to the real voice (word timings from Whisper), put SFX on the impact frames (`hit` on each impact, `whoosh` on smears, `riser` under charge), mix to −14 LUFS, mux with ffmpeg.

## Rules
- Never draw franchise characters or copy art/code from fan films; techniques only. Original cast and UI.
- No image generation, no stock images, no traced frames. Fonts: OFL only (setup.sh).
- No empty glow, no random particle explosions, no crossfades: hard cuts with a 2-frame dip; every effect is caused by an action.
- No dead time: something moves in every frame (motes, wind in cloth, scrolling, camera drift).
- Text ≤ 960 px wide, captions Inter 850 with 7 px ink stroke, 2–3 rows at y≈1600–1700, CTA above y 1500.
- Report honestly: what was rendered, what was checked by eye, what was not.
