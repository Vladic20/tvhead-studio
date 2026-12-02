# tvhead studio: guide for agents

This folder is **tvhead studio**: a local Node app that turns a topic into a narrated motion video (mp4, 1920×1080 or 1080×1920, English and/or Russian). One video = one episode folder `episodes/<id>/` with a `story.json`: a list of scenes, each with one narration line and one picture drawn by code (SVG frames in headless Chrome, then ffmpeg). Voice (TTS), music and sound effects are added at render time. There is no build step and no framework: plain Node 22 ESM.

You are usually here to do one thing: **write `episodes/<id>/story.json` for a job the user approved, and hand the storyboard back to the app.** The user renders the final video from the app.

## Layout

| path | what |
|---|---|
| `episodes/<id>/brief.json` | the user's brief: `topic`, `languages`, `format`, `duration`, `look`, `theme`, `music`, `arc`, `voices`, `notes`, `captions`, `castIdeas`, `worldIdeas`, `libraryItems`, and, when planned in the app, `plan`, `references`, `pack` |
| `episodes/<id>/job.json` | job state (written by the app and the bridge; do not edit by hand) |
| `episodes/<id>/refs/` | reference images uploaded by the user (`refs/library/` = chosen library cards). Look at every one |
| `episodes/<id>/story.json` | what you write |
| `episodes/<id>/build/` | generated: stills, contact sheet, cast sheet, `proposal.md` |
| `handoff/<id>-<agent>/` | the exported task for one job: `instructions.md`, `plan.md`, `context.md`, `prompt.txt`, `docs/` |
| `episodes/demo`, `episodes/promo`, `episodes/look-<name>` | example stories, one per look |
| `app/` (server, UI, bridge), `engine/`, `lib/`, `make.mjs`, `tools/` | the app and the renderer. Not yours to edit during a job |

## Docs

The story API is documented in markdown, not in code comments. Every exported job carries a copy in `handoff/<id>-<agent>/docs/`:

- `story-api.md`: the whole `story.json` API (top level, scene, cast, props, cues, transitions, looks, vertical 9:16). Read it completely before writing; it is the only list of valid names.
- `writing.md`: how the narration sounds, arcs, density.
- `cast-and-world.md`: designing characters and places from the topic.
- `motion.md`: seams, staging, kinetic type, infographics, how to use references.
- `direction.md`: quality rules and acceptance.

The same files live in the `tvhead-video` skill (`references/`) when the tvhead plugin for Claude Code is installed.

## Job flow

Status: `brief` → `storyboarding` → `storyboard` → `rendering` → `done` (`revise` = the user sent notes on the storyboard; `error` at any step).

Bridge commands (run from this folder; they work on the job files, the app does not have to be running):

```
node app/bridge.mjs status                 # is the app running, which jobs wait
node app/bridge.mjs show <id>              # job + brief + feedback + absolute paths of reference images
node app/bridge.mjs claim <id>             # mark the job "storyboard is being written"
node app/bridge.mjs storyboard <id>        # validate story.json, draw one still per scene + the cast sheet, hand it to the user
node app/bridge.mjs fail <id> "message"    # report a problem to the user instead of leaving the job hanging
node app/bridge.mjs wait [--timeout 1800]  # block until a brief or a revision is waiting (used by chat sessions)
node app/bridge.mjs render <id>            # final render: ONLY when the user explicitly asks
node app/bridge.mjs motion-ready <id> <project>   # motion looks only
node app/bridge.mjs motion-init <id>              # create the project from the installed Motion template
```

A job, step by step:

1. `node app/bridge.mjs show <id>`, then `claim <id>`.
2. Read `brief.json`, look at the images in `refs/`. If the brief has a `plan`, follow it scene by scene (`handoff/<id>-<agent>/plan.md` is the readable version).
3. Read the docs and the example story for the brief's `look`.
4. Write `episodes/<id>/story.json`.
5. `node app/bridge.mjs storyboard <id>`. Fix what it reports.
6. Look at `episodes/<id>/build/<lang>/sheet.png` (one still per scene), `build/cast/sheet.png` and the "Checks" list in `build/proposal.md`. Fix obvious problems once and run `storyboard` again.
7. Stop. The user approves in the app and the app renders. If the user sends notes, the job becomes `revise`: edit the existing `story.json` and run `storyboard` again.

## Hard rules

- **Do not render the final video without the user's approval.** No `node make.mjs <id>` without `--stills`, no `bridge.mjs render`, no "approve" request to the app. Stills are free; a render calls the voice API and takes minutes.
- Do not read, print or edit `.env` (API keys). Never put a key into a file, a log or a message.
- Do not edit `engine/`, `lib/`, `app/`, `make.mjs`, other episodes or `job.json` while doing a job. No new npm dependencies.
- Output is 1920×1080 (`"format": "16:9"`) or 1080×1920 (`"format": "9:16"`), nothing else. Take the format from the brief. Coordinates in `story.json` are always the 1280×720 world, also for 9:16 (they are mapped).
- Take `look`, `format`, `languages`, `arc` (unless `auto`), `music` (unless `auto`; `none` → `"music": false`), `captions` and `voices` from the brief. Do not change the user's choices.
- Use only names listed in `story-api.md` (faces, poses, props, layouts, sets, transitions, camera moves). An unknown name fails the build.
- No invented numbers, quotes or facts. Charts, counters and "N %" only with numbers from the brief, the plan or a source the user gave.
- Narration: `say` for every language of the brief, as `{ "en": "...", "ru": "..." }`, written natively in each language (not a word-for-word translation). 6–22 words per scene, about 150 words per minute in total. Write "dollars", not `$`. Never write scene durations: a scene lasts as long as its narration.
- Captions are at most 2 lines on screen: keep every `say` within 22 words, and split a longer thought into two scenes (`"keep": true` continues the same picture).
- Every scene has a `note` (one line: what is on screen) as `{ "en": "...", "ru": "..." }`, also for a one-language video: the app shows it on the storyboard card. Same for `title` and character `name` / `desc`.
- Motion references (`brief.references`): keep the order of elements, the rhythm and the camera moves. Text, colours, characters and data stay ours. Never copy footage, logos or wording, and do not download the referenced videos.
- Looks whose id starts with `motion-` are not built by this engine: they use the `motion-studio` skill and a separate Remotion project. Codex and Claude can follow the same local skill instructions. Run `motion-init` to create the project. If the skill is missing, report that with `bridge.mjs fail`.

## Verify

```
node make.mjs <id> --stills auto --lang <en|ru>   # one PNG per scene + contact sheet → episodes/<id>/build/<lang>/sheet.png; no API calls, no status change
node make.mjs <id> --stills 1.5,7,12 --lang <l>   # stills at those seconds
node make.mjs <id> --cast --offline               # model sheet of the characters and sets → episodes/<id>/build/cast/sheet.png
node app/bridge.mjs show <id>                     # status must be "storyboard" when you are done
```

Only for a finished video the user asked you to check (after a render):

```
node tools/verify.mjs out/<file>.mp4 --w 1920 --h 1080 --duration <seconds>   # codec, size, fps, audio, loudness (1080 / 1920 for 9:16)
node tools/sheet.mjs out/<file>.mp4                                           # → out/<file>.sheet.jpg, one frame every 0.5 s
node tools/sheet.mjs out/<file>.mp4 --at 7.5 --window 0.3                     # every frame around a seam
```

Needs Node 18+ (22 recommended), ffmpeg and Google Chrome (or `CHROME_PATH`). Tests of the app itself: `npm test`.
