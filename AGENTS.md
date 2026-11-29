# tvhead-studio — for coding agents (Codex, ChatGPT, Cursor, Gemini, Claude)

Video skills live in `plugins/tvhead/skills/<name>/`. Each has `SKILL.md` (Claude skill format: front matter + workflow); read it as plain instructions if your agent has no skill loader.

| Task | Skill |
|---|---|
| narrated doodle / cartoon explainer | `tvhead-video` |
| Remotion social reel (motion, cozy-3D, anime opening, phone shot) | `motion-studio` |
| documentary montage from real data | `ai-montage` |
| Blender 3D plates | `blender-3d` |
| code-drawn anime short (ink, cel shading, impact frames) | `anime-ink` (has its own `AGENTS.md`; Blender 3-D cast/locations/VFX library in `anime-ink/blender/`) |

Rules for every skill: no franchise characters, no image generation for frames unless the skill says so, no secrets in commits, render and check before you report.
