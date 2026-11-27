---
name: handoff
description: Hands an approved tvhead studio brief (with its plan and motion references) to the agent that will execute it. Exports a self-contained package (brief, readable plan, precise instructions, ready-to-paste prompt, links and copies of the docs) for Claude Code or OpenAI Codex, and can run Codex CLI on the job or open the studio in Codex Desktop. Use when the user says "отдай в Codex", "экспортируй бриф", "handoff", "run this in Codex", "сделай пакет для Claude Code / Codex", or wants another agent to write the storyboard for a job from the tvhead studio app.
---

# handoff

Planning happens in the studio app (Plan tab). After the user approves a plan, somebody has to execute it: write `episodes/<id>/story.json`, draw the storyboard and hand it back to the app. This skill gives that job to **Claude Code** or to **OpenAI Codex**.

`$STUDIO` = `$TVHEAD_STUDIO` or `~/tvhead-studio`. `${CLAUDE_SKILL_DIR}` = this folder. A job id is the folder name in `$STUDIO/episodes/` (`node app/bridge.mjs status` lists the waiting ones).

## Export

```bash
node "${CLAUDE_SKILL_DIR}/export-codex.mjs"  <jobId> [--studio <dir>] [--open] [--run]
node "${CLAUDE_SKILL_DIR}/export-claude.mjs" <jobId> [--studio <dir>] [--open] [--run]
```

Both write `$STUDIO/handoff/<jobId>-<codex|claude>/` and print the folder and the prompt:

| file | what |
|---|---|
| `brief.json` | copy of the approved brief (`plan`, `references`, `pack` included) |
| `plan.md` | the plan as readable markdown: angle, hook, scene table (beat, seconds, pace, say sample, visual metaphor), ending, risks, references |
| `instructions.md` | the task: goal, steps, story.json rules, constraints, definition of done, how to verify |
| `prompt.txt` | the prompt to paste into the agent |
| `context.md` | absolute paths: docs, the example story for the look, reference images, reference URLs, commands |
| `docs/` | copies of `story-api.md`, `writing.md`, `direction.md`, `cast-and-world.md`, `motion.md`, so the package works without the tvhead-video skill |
| `AGENTS.md` | Codex only: the studio guide (the same file is kept at `$STUDIO/AGENTS.md`) |

The package is rebuilt on every export. The same thing is available in the app: the job card has "Export for Claude", "Export for Codex" and "Run in Codex CLI" (API: `POST /api/handoff/export`, `GET /api/handoff/prompt`, `POST /api/handoff/run`, `GET /api/handoff/status`).

## Who executes

- **Codex CLI** (`--run`, or the button in the app): the app runs `codex exec --skip-git-repo-check --sandbox workspace-write -c sandbox_workspace_write.network_access=true --color never -` in the studio folder with the prompt on stdin, logs to `episodes/<id>/codex.log` and shows the job as "storyboarding". If Codex writes `story.json` but cannot draw the stills in its sandbox, the app draws them. If it stops without a storyboard the job becomes `error` with the reason (not logged in → the user runs `codex login`); the brief stays and can be retried or exported. Env: `TVHEAD_CODEX_BIN` (another executable), `TVHEAD_CODEX_SANDBOX` (for example `danger-full-access`), `TVHEAD_CODEX_MODEL`.
- **Codex Desktop** (`--open`): opens the **studio folder** as the project (`codex app $STUDIO`); the user pastes `prompt.txt`. The project is the studio, not the package, because Codex has to write `episodes/<id>/story.json` and run the bridge there.
- **Claude Code**: `--run` gives the job to the chat session (`brief.engine = "session"`; `node app/bridge.mjs wait` returns it), or the user runs `claude` in `$STUDIO` and pastes `prompt.txt`. The headless Claude run (`engine: "cli"`) is started by the app itself when the job is created.

Tell the user where the package is and what to do next in one or two lines. Never start a render: the user approves the storyboard in the app.

## Limits to state honestly

- Looks starting with `motion-` are built with the **motion-studio** skill, not by the studio engine. Codex has no skill loader: the package tells it to read that skill's `SKILL.md` as a document, and to report a failure when the skill is not installed. Recommend Claude Code for motion looks.
- Codex gets no Claude skills at all: everything it knows comes from `AGENTS.md`, `instructions.md` and `docs/`. If the export prints that the docs were not found, the package is incomplete: install the tvhead plugin (or run the tvhead-video bootstrap) and export again.

## Templates

`templates/` holds the texts with `{{placeholders}}`: `instructions-codex.md`, `instructions-claude.md`, `instructions-motion.md`, `AGENTS.md`. They are a **copy** for reading and editing here; the studio is deployed without this skill, so the files the code actually reads are `$STUDIO/lib/handoff-templates/` (source: `tvhead-video/template/lib/handoff-templates/`), and `template/AGENTS.md` is the same text again. After changing a template, change it there and copy it here; `node --test tests/handoff.test.mjs` in the template fails when the copies differ.

Placeholders: `{{id}}` `{{topic}}` `{{studio}}` `{{jobDir}}` `{{package}}` `{{docs}}` `{{docsNote}}` `{{example}}` `{{look}}` `{{format}}` `{{size}}` `{{duration}}` `{{words}}` `{{languages}}` `{{firstLang}}` `{{copyFields}}` `{{sayShape}}` `{{themeNote}}` `{{planNote}}` `{{referencesNote}}` `{{feedbackNote}}` `{{autoRender}}` `{{doneStatus}}` `{{agent}}` and, for motion looks, `{{motionStyle}}` `{{motionLabel}}` `{{motionSkills}}` `{{motionSkill}}` `{{motionProject}}` `{{motionSkillNote}}`.
