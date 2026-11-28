# tvhead studio 3.0: shared contract for feature modules

Read this fully before writing code. Several agents work in parallel in the same repo; each owns a disjoint set of files.

## Where things are

- Repo: `C:\Users\vlad_\tvhead-studio-src` (git, branch `studio-3.0`). Do NOT commit, do NOT switch branches, do NOT push. The orchestrator commits.
- The studio app lives in `plugins/tvhead/skills/tvhead-video/template/` (called TEMPLATE below). It is copied to `~/tvhead-studio` by `scripts/bootstrap.sh`; never edit `~/tvhead-studio`.
- TEMPLATE layout: `app/server.mjs` (plain `node:http` server, no framework, no dependencies beyond Node 22), `app/jobs.mjs` (job store), `app/library.mjs`, `app/motion.mjs`, `app/ui/` (vanilla JS, no build step: `index.html`, `app.js`, `i18n.js`, `style.css`), `lib/` (engine: story, voice, music, director), `make.mjs` (renderer).
- A job is a folder `episodes/<id>/` with `brief.json`, `job.json`, later `story.json`. Status flow: brief → storyboarding → storyboard → rendering → done.
- Do not touch `plugins/tvhead/skills/motion-studio/` (the owner has uncommitted work there).

## Rules

- Only edit the files listed as yours in your task. If you need a change in a shared file (`app/server.mjs`, `app/ui/app.js`, `app/ui/index.html`, `app/ui/i18n.js`, `app/ui/style.css`, `package.json`), do NOT make it: describe the exact change in your final report.
- No new npm dependencies. Node 22 built-ins only (`fetch`, `node:test`, `node:crypto`, …). ESM everywhere (`"type": "module"`).
- Match the existing code style: compact, few comments (a short header comment per file explaining what it is, like the existing files), no emojis.
- Never print, log or write API keys. Keys come from `process.env` (the server loads TEMPLATE `.env`; `OPENROUTER_API_KEY` is already present in the environment on this machine).
- The server listens on 127.0.0.1 only. Never serve arbitrary filesystem paths: validate ids with a strict regex and resolve files from known roots.
- All user or remote text put into HTML must go through `h()` (escape). Remote data (LLM output, scraped pages) is untrusted.
- Windows machine (Git Bash). Use `path.join`, `spawn(..., { shell: process.platform === 'win32' })` for `.cmd` shims such as `codex` and `claude`, `windowsHide: true`.
- User data folders under TEMPLATE (all git-ignored, create on demand): `plans/`, `handoff/`, `cache/`, `packs/`.
- Tests: `node:test` files in TEMPLATE `tests/<your-name>.test.mjs`; run with `node --test tests/<your-name>.test.mjs` from TEMPLATE. Tests must not need the network (inject `fetch`) and must clean up what they create.
- To try the server, run it from TEMPLATE on YOUR port (given in your task): `TVHEAD_PORT=<port> node app/server.mjs`, stop it with `curl -X POST localhost:<port>/api/shutdown`. Never touch port 4777 (the owner's running app). Delete any test jobs/plans/packs you created under TEMPLATE (`episodes/<id>`, `plans/…`), and delete `episodes/_theme_*` leftovers if the server was stopped while rendering thumbnails.
- Never start a video render (`make.mjs` without `--stills`, `approve` endpoint) and never run a full Stream Clipper job.

## Server side: feature module

`app/server.mjs` imports every feature module and, for each request (after static files, before the built-in API), calls:

```js
export async function route(ctx) → boolean   // true = you sent the response
export async function init({ STUDIO, running, VERSION })   // optional, called once after listen (do not block: no await on network before returning is fine, errors are logged)
export function dispose()                    // optional, called on shutdown (kill child processes)
```

`ctx = { req, res, url /* URL */, p /* pathname */, M /* method */, send(res, code, body /* object → JSON */, type?), body() /* → parsed JSON body, up to 120 MB */, serveAbs(file) /* streams an absolute file with Range support */, running /* Map id → child process */, STUDIO, VERSION }`

Errors thrown inside `route` become `{ error, code }` with 400 (if `e.code` set) or 500. Use your own URL prefix only:

| module | file | URL prefix |
| --- | --- | --- |
| planning | `app/plan-api.mjs` | `/api/ideation/*`, `/api/plans*` |
| handoff | `app/handoff-api.mjs` | `/api/handoff*` |
| references | `app/refs.mjs` | `/api/refs*` |
| clipper | `app/clipper.mjs` | `/api/clipper*` |
| packs | `app/packs.mjs` | `/api/packs*` |

Helpers you may import: `app/jobs.mjs` → `STUDIO, EPISODES, getJob, saveJob, setStatus, listJobs, createJob, jobDir, readJson, writeJson, slugify`; `lib/story.mjs` → `LOOKS, THEMES`; `app/motion.mjs` → `MOTION_STYLES, isMotionLook`; `app/library.mjs` → `listLibrary`.

Existing API you can rely on:

- `GET /api/status` → `{ version, tts, claude: { watching, cli, cliLogin }, codex: { cli }, ideation: bool /* OpenRouter key present */, … }`
- `GET /api/looks` → `{ looks: [{ id, label, theme, music, family: 'tvhead'|'motion' }], music: [...] }`
- `GET /api/library` → library cards `[{ id, kind: character|world|style|idea, title, notes, images }]`
- `POST /api/jobs` creates a job. Body: `{ topic (required), languages: ['en'|'ru'], format: '16:9'|'9:16', duration (15..300 s), theme, look, music, arc: 'auto'|'heartbeat'|'payoff', voices: { en, ru }, notes, captions, autoRender, engine: 'cli' | 'session' | 'codex', refs: [{ name, data: dataURL }], castIdeas, worldIdeas, invent, library: [cardId], uiLang, plan: <object, < 80 KB>, planId, references: [{ id, title, author, url, poster, tags[], prompt, keep }] (max 8), pack: { id, title } }`. Returns the job. `engine: 'cli'` runs headless Claude Code at once, `'codex'` runs `startCodexCli` from `lib/handoff.js`, `'session'` waits for a chat session.
- `GET /api/jobs`, `GET /api/jobs/<id>`.

## Client side: feature script

`app/ui/index.html` already has an empty `<main class="layout one" id="<name>View" data-view="<name>" hidden></main>` for `plan`, `refs`, `packs`, `clipper`, a nav tab for each (with a counter span `#refsCount`, `#packsCount`, `#clipperCount`), and loads `/ui/<name>.css` and `/ui/<name>.js` (classic scripts, after `i18n.js` and `app.js`; also `/ui/handoff.js`).

Globals from `app.js` / `i18n.js` you use (do not redefine them): `$` (querySelector), `h(s)` (HTML escape), `api(path, { method, body })` (JSON fetch, throws `Error(message)`), `t(key, vars)`, `I18N`, `UI` ('ru'|'en'), `applyI18n(root)`, `LS.get(k, def)` / `LS.set(k, v)`, `state` (brief form state: `lang, format, look, theme, music, picked /* Set of library ids */, library, status`), `setView(name)`, `setLook(id)`, `setFormat(f)`, `setLang(l)`, `setMusic(m)`, `refreshJobs()`, `refreshDetail(true)`, `fmt(seconds)`, `tvSvg()`.

The plug-in bus:

```js
TVH.view('refs', { show() { /* called every time the tab opens */ } });
TVH.on(event, fn); TVH.emit(event, data);
```

Events (payloads are plain objects):

| event | payload | emitted by | meaning |
| --- | --- | --- | --- |
| `ui:lang` | `'ru'|'en'` | app.js | interface language changed: re-render your view |
| `status` | `/api/status` object | app.js, every 4 s | |
| `detail:render` | `{ job, el }` | app.js | the job detail card (`#detail` in the Studio tab) was re-rendered: you may append buttons to `el` |
| `jobs:changed` | job | anyone who created a job | |
| `ref:use` | `{ id, title, author, url, poster, tags[], prompt, kind: 'prompt'|'skill' }` | refs.js | the user wants this motion reference in the video they are planning. plan.js listens and adds it to the current plan's references |
| `pack:apply` | pack (see below) | packs.js | the user picked a style pack. plan.js listens and prefills the plan |
| `plan:idea` | `{ idea, look?, format?, references?[] }` | anyone | open the Plan tab with this idea prefilled. plan.js listens |
| `pack:capture` | `{ reply(fields) }` | packs.js | plan.js answers by calling `reply({ look, format, duration, languages, music, arc, captions, voices, library[], castIdeas, worldIdeas, notes, references[] })` with the current plan settings, so the user can save them as a pack |

Style pack object (`GET /api/packs` → array): `{ id, title, description, look, theme, format, duration, languages[], music, arc, captions, voices{}, library[] /* card ids */, castIdeas, worldIdeas, notes /* standing instructions: tone, rules */, references[] /* same shape as in POST /api/jobs */, cover /* url or null */, builtin, createdAt }`.

i18n: add your strings in your own script, at the top:

```js
Object.assign(I18N.ru, { 'refs.h': 'Референсы', … }); Object.assign(I18N.en, { 'refs.h': 'References', … });
```

Prefix every key with your module name. Both languages are required; Russian is the main one (write natural Russian, no bureaucratese). Re-render on `ui:lang`.

## Look and feel (evolution of the current UI, not a new design)

The app has a hand-drawn "doodle" identity: paper-grey background, ink outlines `var(--line) solid var(--ink)`, hard offset shadows `var(--shadow)`, the `Hand` font for headings/buttons/chips, one accent `var(--accent)` (orange-red). Reuse the existing classes instead of inventing parallel ones: `.card`, `.btn`, `.btn.primary`, `.btn.big`, `.seg` (+ `.small`) with `role=radio` buttons and `aria-checked`, `.chip`, `.field`, `.hint`, `.steps` / `.step` (`.done`, `.now`), `.row`, `.libgrid`, `.mgrid` / `.mcard` (media cards), `.empty`, `.notice`, `.err`, `.meta`, `dialog` + `.dlg`. Read `app/ui/style.css` and `app/ui/index.html` first.

- Your CSS goes only into your `/ui/<name>.css`, every selector scoped under `#<name>View` or prefixed `.<name>-`. Use the CSS variables, no new colours except tints of them, no gradients-as-decoration, no emojis.
- Body text is system-ui 15px; small text never under 12px; keep 8px spacing rhythm; generous line length limits for prose (`max-width: 70ch`).
- Every interactive element is a real `<button>`/`<a>`/`<input>` with a visible `:focus-visible` (already global), an accessible name, and a disabled/loading state. Long operations show progress text, not a frozen button. Empty states explain what to do next. Errors say what went wrong and what to do.
- Layout must work from 360px to wide desktop (`.layout` is a CSS grid; under 960px one column).
- Respect `prefers-reduced-motion`; transitions only on `transform`/`opacity`, under 200 ms.
