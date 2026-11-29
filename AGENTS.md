# tvhead-studio — instructions for any coding agent (Codex, ChatGPT, Claude, Cursor, Gemini)

This repo turns an idea into a finished video (mp4). Five video skills live in `plugins/tvhead/skills/<name>/`.
Each skill has a `SKILL.md`: YAML front matter + the step-by-step workflow. If your agent has no skill loader, open the skill's `SKILL.md` (and its `AGENTS.md` if present) and follow it as plain instructions.

## 1. Pick the skill

| User asks for | Skill | Start here |
|---|---|---|
| narrated explainer (doodle, cartoon, Dota-like, pixel, comic…), local studio app | `tvhead-video` | `plugins/tvhead/skills/tvhead-video/SKILL.md` |
| Remotion social reel: motion mascot, cozy-3D tower / film set, anime opening, phone shot | `motion-studio` | `plugins/tvhead/skills/motion-studio/SKILL.md` |
| documentary montage from real data, charts, archive photos | `ai-montage` | `plugins/tvhead/skills/ai-montage/SKILL.md` |
| Blender 3-D plates (clay mascot, PNG + alpha for compositing) | `blender-3d` | `plugins/tvhead/skills/blender-3d/SKILL.md` |
| anime short: code-drawn 2-D/2.5-D, **or** Blender 3-D with VRM cast, 26 locations, props, VFX, fight cameras | `anime-ink` | `plugins/tvhead/skills/anime-ink/AGENTS.md`, then `blender/README.md` for 3-D |

## 2. Paths in SKILL.md
`SKILL.md` files use `${CLAUDE_SKILL_DIR}` = the folder of that skill. Outside Claude Code set it yourself before running commands:
```bash
export CLAUDE_SKILL_DIR="$PWD/plugins/tvhead/skills/<skill-name>"
```
`$STUDIO` in `tvhead-video` = `~/tvhead-studio` (created by its `scripts/bootstrap.sh`).

## 3. Quick start per skill
```bash
# tvhead-video
bash plugins/tvhead/skills/tvhead-video/scripts/bootstrap.sh            # → ~/tvhead-studio
cd ~/tvhead-studio && node make.mjs <slug> --stills auto && node make.mjs <slug>

# motion-studio / ai-montage (Remotion)
bash plugins/tvhead/skills/motion-studio/scripts/setup-kit.sh
bash plugins/tvhead/skills/motion-studio/scripts/new-project.sh ~/Desktop/MOTION/<slug> <reel|tower|set|anime|screen>
npm run voice && npm run asr && npm run music && npm run stills -- 60,200 && npm run render && npm run seams

# blender-3d
blender -b --factory-startup -P plugins/tvhead/skills/blender-3d/scripts/plate.py -- --out out/plate --frames 60 --res 1080x1920 --look cozy --shot turntable

# anime-ink, 2-D engine
bash plugins/tvhead/skills/anime-ink/scripts/setup.sh && cd plugins/tvhead/skills/anime-ink/engine
~/.venvs/anime-ink/bin/python film/render.py --sheet

# anime-ink, Blender 3-D library (needs Blender 5.2 + "VRM format" extension; GPU PC recommended)
cd plugins/tvhead/skills/anime-ink/blender && bash fetch_models.sh
blender -b -P examples/cast_contact.py          # never add --factory-startup (disables VRM)
```

## 4. Workflow every skill follows
1. **Brief → storyboard first.** Write the shot list / story and show it to the user (table or contact sheet) before any full render.
2. **Stills / contact sheet**, open the images yourself, fix problems.
3. **Render** the final video (vertical = 1080×1920, 24–30 fps, H.264, yuv420p).
4. **QA** with the skill's check script (size, fps, duration, frozen frames, safe zones), look at the result.
5. **Audio** (voice, music, SFX) last, re-timed to the picture.
6. Report only checks you actually ran.

## 5. Rules
- Original characters only: no franchise characters, names, costumes or copied frames.
- No image generation for frames unless the skill says so.
- Assets with licences only (CC0 preferred, CC-BY with credit in the catalog). Big binaries (models, audio) are downloaded by scripts, never committed.
- Captions inside the platform safe zone (anime-ink: x 120–780, y 288–1248 on 1080×1920).
- No secrets in commits. Keys come from the environment (`OPENROUTER_API_KEY` etc.).
