# Task for {{agent}}: motion job `{{id}}`

**Topic:** {{topic}}
**Look:** `{{look}}` ({{motionLabel}}) · **format:** 9:16 (1080×1920) · **length:** about {{duration}} s · **narration:** {{firstLang}}

## Goal

Build the storyboard of a motion reel for this job and hand it to the studio app (`{{studio}}`). The user approves in the app and the app renders. You do not render the video.

The **motion-studio** skill supplies a Remotion project template and scripts for these looks. Read the local instructions for {{motionSkills}}. {{motionSkillNote}}

{{feedbackNote}}

## Steps

1. From `{{studio}}`: `node app/bridge.mjs show {{id}}` (its `motion` block repeats these steps), then `node app/bridge.mjs claim {{id}}`.
2. Read `{{jobDir}}/brief.json` and every image in `{{jobDir}}/refs/`. {{planNote}} {{referencesNote}}
3. Run `node app/bridge.mjs motion-init {{id}}`. On a revision it returns the existing project folder.
4. In `{{motionProject}}`: write `tools/script.mjs` for this topic (keep the style's scene ids and structure; hook in the first line; call to action at the end; numbers only from the brief or real data), check `tools/voice.mjs` against `languages[0]` and `voices` in the brief, then `npm run voice`, `npm run asr`, `npm run music`, and adapt the scene components so every on-screen text matches the new script. For phone and screen scenes, show the selected executor when the topic calls for one.
5. `npx tsc --noEmit -p .`, `npm run stills -- <one frame per scene>`, look at `out/stills/sheet.jpg`, fix obvious problems once.
6. Write `{{jobDir}}/motion.json` as `{"title": "...", "scenes": [{"id": "<scene id>", "note": "one line: what is on screen"}]}` (keep other keys if the file exists).
7. From `{{studio}}`: `node app/bridge.mjs motion-ready {{id}} "{{motionProject}}"`.

## Constraints

- **Never run `npm run render` or `npm run deliver`**: the app does that after the user approves.
- The project folder is outside the studio: you need write access to `{{motionProject}}` and network access (npm, the voice API). If you do not have them, or the skill is missing, run `node app/bridge.mjs fail {{id}} "<what is missing>"` and stop. Do not fake a result and do not switch to another pipeline.
- Do not touch `.env`. No invented numbers. Do not copy footage, logos or wording from references.

## Definition of done

- `{{motionProject}}/out/stills/sheet.jpg` exists and you looked at it.
- `node app/bridge.mjs show {{id}}` reports status {{doneStatus}}.
