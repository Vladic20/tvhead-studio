# Task for {{agent}}: storyboard for job `{{id}}`

**Topic:** {{topic}}
**Look:** `{{look}}` · **format:** {{format}} ({{size}}) · **length:** about {{duration}} s · **narration:** {{languages}}

## Goal

Write `{{jobDir}}/story.json` for this job and hand the storyboard to the user through the studio app. The user reviews the storyboard in the app and starts the final render there. You do not render the video.

tvhead studio is a local Node app in `{{studio}}`. A video is a `story.json`: a list of scenes, each with one narration line (`say`) and one picture drawn by code. Timing comes from the voice, so you never write seconds. You have no special skill or plug-in for this: the docs in this package are everything.

{{feedbackNote}}

## Before you start

- Work in `{{studio}}` (cd there; all commands below are relative to it). Read `{{studio}}/AGENTS.md`.
- Read `plan.md` and `context.md` in this package (`{{package}}`).
- Read the docs{{docsNote}}: `{{docs}}/story-api.md` completely (it is the only list of valid names), then `writing.md`, `cast-and-world.md`, `motion.md`, `direction.md` in the same folder.
- Read the example story for this look: `{{example}}`.

## Steps

1. `node app/bridge.mjs show {{id}}`: prints the job, the brief, any feedback and the absolute paths of the reference images.
2. `node app/bridge.mjs claim {{id}}`: the app shows that the storyboard is being written.
3. Read `{{jobDir}}/brief.json`. Look at every image in `{{jobDir}}/refs/` (and `refs/library/`): they are the user's characters, places and style references.
4. {{planNote}}
5. {{referencesNote}}
6. Write `{{jobDir}}/story.json` (rules below).
7. `node app/bridge.mjs storyboard {{id}}`: validates the story, draws one still per scene and the cast sheet, writes `build/proposal.md`, and moves the job to "check the storyboard" in the app. No paid API calls. If it prints an error or warnings, fix `story.json` and run it again.
8. Look at `{{jobDir}}/build/{{firstLang}}/sheet.png` (the contact sheet), `{{jobDir}}/build/cast/sheet.png` and the "Checks" list in `{{jobDir}}/build/proposal.md`. Fix overlaps, things off-frame, empty or cluttered frames, wrong faces and anything that departs from the plan. One round of fixes, then run step 7 again.
9. Stop and report: scenes written, what you fixed after looking at the sheet, anything the user should check.

## story.json rules

- Top level: `"title"` as `{ "en": "...", "ru": "..." }`, then copy from the brief: {{copyFields}}. {{themeNote}}
- Illustrated looks only: design the cast and world first. 2–4 named `characters` and 2–4 scene `set`s that come from the meaning of the topic and from the brief's `castIdeas`, `worldIdeas` and `libraryItems` (`cast-and-world.md`). Not the bare default figure on an empty page, unless the plan asks for it.
- Every scene has `say` as `{{sayShape}}`: written natively in each language, not translated word for word. 6–22 words per scene; about {{words}} words in total per language for {{duration}} s (about 2.5 words per second).
- Every scene has `note` as `{ "en": "...", "ru": "..." }`: one line describing the picture. The app shows it on the storyboard card.
- Never write durations. Plan seconds are targets: hit them with the length of the line. Items appear on a spoken word (`"on"`) or at a fraction of the scene (`"at"`); in a multilingual story give `at`, or `on` per language.
- Use only the faces, poses, props, layouts, sets, transitions and camera names listed in `story-api.md`. An unknown name fails the build.
- Every scene has a visual metaphor and something that happens on a key word. One recurring hero with an `id`; `"keep": true` continues the same picture across beats. Transitions: default `curve`, 2–3 types per film, the strong ones only where they mean something.
- Kinetic type (`"layout": "title"`) for the hook and the takeaway. Infographics only with real numbers.
- No invented numbers, quotes or facts: only what the brief or the plan gives. Write "dollars", not `$`, inside `say`.
- Captions stay within 2 lines: keep each line within 22 words, split longer thoughts into two scenes.
- Coordinates are the 1280×720 world, also for 9:16 (they are mapped; see "Vertical 9:16" in `story-api.md`).

## Constraints

- **Do not render the final video.** No `node make.mjs {{id}}` without `--stills`, no `node app/bridge.mjs render`, no approve request to the app. {{autoRender}}
- Do not read or edit `.env`. Do not edit `engine/`, `lib/`, `app/`, `make.mjs`, `job.json` or other episodes. No new dependencies.
- Do not change the user's choices from the brief (look, format, languages, music, voices).
- Do not download or copy the referenced videos.
- If you cannot finish, run `node app/bridge.mjs fail {{id}} "<reason>"` so the user sees it in the app.

## Definition of done

- `{{jobDir}}/story.json` exists, is valid JSON and follows the plan scene by scene (same order, same hook and ending).
- `node app/bridge.mjs storyboard {{id}}` finished without errors or warnings.
- `node app/bridge.mjs show {{id}}` reports status {{doneStatus}}.
- You looked at the contact sheet and no frame has overlapping, cut-off or missing elements.

## How to verify

```
node app/bridge.mjs show {{id}}                                  # status and paths
node make.mjs {{id}} --stills auto --lang {{firstLang}}          # redraw the stills without touching the job status
node make.mjs {{id}} --cast --offline                            # cast and sets sheet
```

Sheets: `{{jobDir}}/build/<lang>/sheet.png`, `{{jobDir}}/build/cast/sheet.png`. Checks: `{{jobDir}}/build/proposal.md`.

{{productionNote}}
