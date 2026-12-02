# Task for {{agent}}: storyboard for job `{{id}}`

**Topic:** {{topic}}
**Look:** `{{look}}` · **format:** {{format}} ({{size}}) · **length:** about {{duration}} s · **narration:** {{languages}}

## Goal

Use the **tvhead-video** skill, section "App jobs", to write `{{jobDir}}/story.json` and hand the storyboard to the user through the studio app (`{{studio}}`). The user approves in the app and the app renders. You do not render the video.

{{feedbackNote}}

## Steps

1. Run `claude` in `{{studio}}` and paste `prompt.txt` from this package (`{{package}}`), or let the app's chat session pick the job up (`node app/bridge.mjs wait`).
2. `node app/bridge.mjs claim {{id}}`.
3. Read `{{jobDir}}/brief.json` and every image in `{{jobDir}}/refs/`.
4. {{planNote}}
5. {{referencesNote}}
6. For illustrated looks, design the cast and world (`references/cast-and-world.md`), write `story.json`: copy from the brief {{copyFields}}; every scene has `say` as `{{sayShape}}` and a `note` as `{ "en": "...", "ru": "..." }`. {{themeNote}}
7. `node app/bridge.mjs storyboard {{id}}`, then Read `{{jobDir}}/build/{{firstLang}}/sheet.png`, the cast sheet and `build/proposal.md`; fix obvious problems once and run it again.

## Constraints

- **Do not render the final video**: the app does that after the user approves. {{autoRender}}
- Only names from `references/story-api.md`. No invented numbers. Captions within 2 lines (lines of 6–22 words).
- Do not touch `.env`. Do not change the user's choices from the brief.
- If you cannot finish: `node app/bridge.mjs fail {{id}} "<reason>"`.

## Definition of done

- `story.json` follows the plan scene by scene; `node app/bridge.mjs storyboard {{id}}` ran clean.
- `node app/bridge.mjs show {{id}}` reports status {{doneStatus}}.

## How to verify

```
node app/bridge.mjs show {{id}}
node make.mjs {{id}} --stills auto --lang {{firstLang}}
```

The skill's docs are copied into `{{package}}/docs/`{{docsNote}} in case the skill is not installed; `context.md` lists every path.

{{productionNote}}
