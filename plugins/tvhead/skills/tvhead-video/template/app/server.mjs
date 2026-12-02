#!/usr/bin/env node
// tvhead studio app — local web UI for briefs, storyboards and renders.  node app/server.mjs  →  http://localhost:4777
// Claude sees the app through files (.app.json, episodes/<id>/job.json) and the bridge: `node app/bridge.mjs status|wait|…`.
// Listens on 127.0.0.1 only. No dependencies beyond Node.
import './env.mjs';
import '../lib/net.mjs';
import http from 'node:http';
import { spawn, spawnSync } from 'node:child_process';
import { createReadStream, existsSync, statSync, readFileSync, writeFileSync, mkdirSync, rmSync, unlinkSync, copyFileSync, createWriteStream } from 'node:fs';
import path from 'node:path';
import { STUDIO, EPISODES, APP_STATE, getJob, saveJob, setStatus, setJobEngine, listJobs, createJob, claudeWatching, jobDir, readJson, writeJson } from './jobs.mjs';
import { THEMES, LOOKS, localize, storyLanguages, resolveFormat } from '../lib/story.mjs';
import { MUSIC_PRESETS } from '../lib/music.mjs';
import { compareScene, chooseComparison } from './compare.mjs';
import { prepareProduction } from './production.mjs';
import { PRESENTER_TYPES, PRESENTER_PALETTES, PRESENTER_ACTIONS, sceneCard, sceneVisual, templateReview } from '../lib/production.mjs';
import { defaultVoice, provider } from '../lib/voice.mjs';
import { listLibrary, addLibraryItem, updateLibraryItem, deleteLibraryItem, attachToJob, seedLibrary } from './library.mjs';
import { MOTION_STYLES, isMotionLook, MEDIA_ROOT, listMedia, mediaPath, mediaThumb, warmThumbs, motionBoard, startMotionRender, skillDir } from './motion.mjs';
import { PARTS, PARTS_EN } from '../lib/parts.mjs';
import { HAS_CODEX_CLI, startCodexCli, codexStatus, validCodexModel, productionAuthorNote } from '../lib/handoff.js';
// feature modules (3.0): each exports route(ctx) → true when it answered, and optionally init(ctx) / dispose()
import * as planApi from './plan-api.mjs';
import * as handoffApi from './handoff-api.mjs';
import * as refsApi from './refs.mjs';
import * as clipperApi from './clipper.mjs';
import * as packsApi from './packs.mjs';
const FEATURES = [planApi, handoffApi, refsApi, clipperApi, packsApi];

const PORT = +(process.env.TVHEAD_PORT || 4777), VERSION = '3.0.0';
const HAS_CLAUDE_CLI = !spawnSync(process.platform === 'win32' ? 'where' : 'which', ['claude']).status;
const running = new Map();   // id → child process (render / claude)

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.md': 'text/plain; charset=utf-8',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif', '.svg': 'image/svg+xml', '.mp4': 'video/mp4', '.srt': 'text/plain; charset=utf-8', '.woff2': 'font/woff2', '.mp3': 'audio/mpeg', '.log': 'text/plain; charset=utf-8' };
const SERVE_ROOTS = ['episodes', 'out', 'app/ui', 'app/thumbs', 'fonts', 'library'].map(d => path.join(STUDIO, d) + path.sep);

function send(res, code, body, type = 'application/json') {
  res.writeHead(code, { 'Content-Type': type, 'Cache-Control': 'no-store' });
  res.end(type === 'application/json' ? JSON.stringify(body) : body);
}
function serveFile(req, res, rel) {
  const file = path.resolve(STUDIO, decodeURIComponent(rel));
  if (!SERVE_ROOTS.some(r => file.startsWith(r)) || !existsSync(file) || !statSync(file).isFile()) return send(res, 404, { error: 'not found' });
  const size = statSync(file).size, type = MIME[path.extname(file).toLowerCase()] || 'application/octet-stream';
  const range = req.headers.range && req.headers.range.match(/bytes=(\d*)-(\d*)/);
  if (range) {   // video seeking
    const a = range[1] ? +range[1] : 0, b = range[2] ? Math.min(+range[2], size - 1) : size - 1;
    res.writeHead(206, { 'Content-Type': type, 'Content-Range': `bytes ${a}-${b}/${size}`, 'Accept-Ranges': 'bytes', 'Content-Length': b - a + 1 });
    return createReadStream(file, { start: a, end: b }).pipe(res);
  }
  res.writeHead(200, { 'Content-Type': type, 'Content-Length': size, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-store' });
  createReadStream(file).pipe(res);
}
function serveAbs(req, res, file) {   // media from MEDIA_ROOT, only via ids from listMedia()
  if (!file || !existsSync(file)) return send(res, 404, { error: 'not found' });
  const size = statSync(file).size, type = MIME[path.extname(file).toLowerCase()] || 'application/octet-stream';
  const range = req.headers.range && req.headers.range.match(/bytes=(\d*)-(\d*)/);
  if (range) { const a = range[1] ? +range[1] : 0, b = range[2] ? Math.min(+range[2], size - 1) : size - 1;
    res.writeHead(206, { 'Content-Type': type, 'Content-Range': `bytes ${a}-${b}/${size}`, 'Accept-Ranges': 'bytes', 'Content-Length': b - a + 1 }); return createReadStream(file, { start: a, end: b }).pipe(res); }
  res.writeHead(200, { 'Content-Type': type, 'Content-Length': size, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-store' }); createReadStream(file).pipe(res);
}
function body(req) {
  return new Promise((resolve, reject) => {
    let n = 0; const chunks = [];
    req.on('data', c => { n += c.length; if (n > 120 * 1048576) { reject(new Error('request too large')); req.destroy(); } else chunks.push(c); });
    req.on('end', () => { try { resolve(chunks.length ? JSON.parse(Buffer.concat(chunks).toString('utf8')) : {}); } catch (e) { reject(e); } });
  });
}

// ─── storyboard view of a job: scenes with narration per language, transition, thumbnail ─────────
function storyboard(id, ui) {   // ui: interface language for notes / names (falls back to the first narration language)
  const story = readJson(path.join(jobDir(id), 'story.json'));
  if (!story) return null;
  const brief = readJson(path.join(jobDir(id), 'brief.json')) || {};
  const langs = brief.production && brief.languages?.length ? brief.languages : storyLanguages(story), first = langs[0];
  const look = LOOKS[brief.look]?.template ? brief.look : story.look || 'doodle';
  const template = LOOKS[look]?.template;
  const presenter = (brief.production || story.production)?.presenter;
  const presenterActions = presenter?.source && presenter.source !== "none" ? PRESENTER_ACTIONS : null;
  const stillsDir = `episodes/${id}/build/${first}/stills`;
  const tl = (() => { try { const s = readFileSync(path.join(jobDir(id), 'build', first, 'timeline.js'), 'utf8'); return JSON.parse(s.split('window.TL = ')[1].replace(/;\s*$/, '')); } catch { return null; } })();
  return {
    title: localize(story.title, first) || id, languages: langs, format: (() => { try { return resolveFormat((brief.production && brief.format) || story.format).id; } catch { return '16:9'; } })(), theme: typeof story.theme === 'object' ? story.theme.preset || 'custom' : story.theme || LOOKS[story.look]?.theme || 'paper', look, ...(template ? { cardFields: ['title', 'kicker', ...(template === 'stack' ? [] : ['detail']), ...(['minimal', 'paper'].includes(template) ? ['items'] : [])] } : {}),
    review: templateReview(story, brief), presenterActions,
    mood: story.mood || 'dark', duration: tl?.duration ?? null,
    director: (() => {   // Phase A proposal + AI-video prompts written by make.mjs (lib/director.mjs)
      const p = path.join(jobDir(id), 'build', 'proposal.md'); if (!existsSync(p)) return null;
      const checks = (readFileSync(p, 'utf8').match(/^- ⚠ .*$/gm) || []).map(l => l.slice(4)), v = statSync(p).mtimeMs | 0;
      return { proposal: `/files/episodes/${id}/build/proposal.md?v=${v}`, prompts: `/files/episodes/${id}/build/${first}/prompts.md?v=${v}`, checks: checks.length, checkText: checks.join(' · ') };
    })(),
    cast: (() => {   // model sheet written by "make.mjs <id> --cast" (characters + environments Claude designed)
      const cj = readJson(path.join(jobDir(id), 'build', 'cast', 'cast.json'));
      const chars = Object.entries(story.characters || {}).filter(([k]) => k !== '*').map(([k, c]) => ({ id: k, name: localize(c.name, ui || first) || k, desc: localize(c.desc, ui || first) || '' }));
      if (!cj && !chars.length) return null;
      const v = cj ? statSync(path.join(STUDIO, cj.sheet)).mtimeMs | 0 : 0;
      return { characters: chars, items: cj?.items || [], frames: (cj?.frames || []).map(f => `/files/${f}?v=${v}`) };
    })(),
    scenes: story.scenes.map((s, i) => ({
      i, presenterAction: PRESENTER_ACTIONS.includes(s.presenterAction) ? s.presenterAction : "auto", ...(template ? { cards: Object.fromEntries(langs.map(l => [l, sceneCard(localize(s, l), localize(story.title, l))])) } : {}), note: localize(s.note, ui || first) || '', say: Object.fromEntries(langs.map(l => [l, localize(s.say, l) || ''])),
      transition: i === 0 ? null : (typeof s.transition === 'object' ? s.transition?.type : s.transition) || (s.keep ? 'none' : story.transition || 'curve'),
      layout: s.layout || null, keep: !!s.keep, cam: typeof s.cam === 'string' ? s.cam : s.cam ? 'focus' : 'push',
      from: tl?.scenes[i]?.from ?? null, to: tl?.scenes[i]?.to ?? null,
      thumb: existsSync(path.join(STUDIO, stillsDir, `s_${String(i).padStart(3, '0')}.png`)) ? `/files/${stillsDir}/s_${String(i).padStart(3, '0')}.png?v=${statSync(path.join(STUDIO, stillsDir, `s_${String(i).padStart(3, '0')}.png`)).mtimeMs | 0}` : null,
    })),
  };
}

// ─── run make.mjs with --json and mirror its progress into job.json ─────────────────────────────
function runMake(id, args, { onDone } = {}) {
  const log = createWriteStream(path.join(jobDir(id), 'make.log'), { flags: 'a' });
  const p = spawn(process.execPath, [path.join(STUDIO, 'make.mjs'), id, '--json', ...args], { cwd: STUDIO });
  running.set(id, p);
  let buf = '', last = 0, err = '';
  const onLine = line => {
    log.write(line + '\n');
    if (!line.startsWith('@@')) { if (line.includes('✗')) err = line.replace(/^.*✗\s*/, ''); return; }
    let ev; try { ev = JSON.parse(line.slice(2)); } catch { return; }
    const job = getJob(id); if (!job) return;
    if (ev.stage === 'frames' && Date.now() - last < 700) return; last = Date.now();
    job.progress = { ...ev, at: Date.now() };
    if (ev.stage === 'done') job.outputs = { ...(job.outputs || {}), [ev.lang]: ev };
    if (ev.stage === 'error') job.error = ev.message;
    saveJob(job);
  };
  const feed = d => { buf += d; let i; while ((i = buf.indexOf('\n')) >= 0) { onLine(buf.slice(0, i).replace(/\r/g, '')); buf = buf.slice(i + 1); } };
  p.stdout.on('data', feed); p.stderr.on('data', feed);
  p.on('exit', code => { running.delete(id); log.end(); onDone && onDone(code, err); });
  return p;
}
function startRender(id) {
  const job = getJob(id);
  if (!job || running.has(id)) return job;
  setStatus(id, 'rendering', 'Рендер запущен', { progress: null, error: null, outputs: {} });
  runMake(id, [], { onDone: (code, err) => code === 0 ? setStatus(id, 'done', 'Видео готово') : setStatus(id, 'error', 'Рендер упал', { error: err || `make.mjs exited ${code}` }) });
  return getJob(id);
}
function autoRenderWhenReady(id) {
  const job = getJob(id);
  if (!job?.brief?.autoRender || job.status !== 'storyboard' || running.has(id)) return;
  if (job.brief.family === 'motion') return startMotionRender(id, running);
  const story = readJson(path.join(jobDir(id), 'story.json'));
  if (!story || templateReview(story, job.brief).length) return;
  return startRender(id);
}
function restill(id, next = 'storyboard') {
  const story = readJson(path.join(jobDir(id), 'story.json')); if (!story) return;
  const brief = getJob(id)?.brief;
  runMake(id, ['--stills', 'auto', '--lang', (brief?.production && brief.languages?.[0]) || storyLanguages(story)[0]], { onDone: (code, err) => {
    if (code !== 0) return setStatus(id, 'error', 'Не удалось отрисовать раскадровку', { error: err });
    if (story.characters || story.set || story.scenes.some(sc => sc.set)) runMake(id, ['--cast', '--offline'], { onDone: () => setStatus(id, next, 'Кадры раскадровки обновлены') });
    else setStatus(id, next, 'Кадры раскадровки обновлены');
  } });
}

// ─── autonomous mode: the app asks Claude Code (headless) to write the storyboard ───────────────
function startClaudeCli(id, feedback) {
  const brief = readJson(path.join(jobDir(id), 'brief.json')) || {};
  if (brief.engine === 'codex') return startCodexCli(id, feedback, { running, onReady: autoRenderWhenReady });
  if (!HAS_CLAUDE_CLI || running.has(id)) return false;
  if (isMotionLook(brief.look)) return startClaudeMotion(id, brief, feedback);
  const prompt = `Use the tvhead-video skill. You are processing a job from the tvhead studio app in ${STUDIO}.
Job id: ${id}. ${feedback ? `The user sent storyboard feedback: "${feedback}". Revise episodes/${id}/story.json accordingly.` : `Read episodes/${id}/brief.json (and any images in episodes/${id}/refs/) and write episodes/${id}/story.json.`}
${productionAuthorNote(brief)}
${brief.plan ? 'The brief has an approved "plan" (angle, hook, scene structure with visual metaphors, rhythm, ending) and may have "references" (motion references: keep the order of elements, rhythm and camera moves; text, colours and data stay ours): follow the plan scene by scene, do not re-invent the structure. ' : ''}Follow SKILL.md section "App jobs": claim with \`node app/bridge.mjs claim ${id}\`, for illustrated looks, design the cast and world (story "characters" + scene "set", see references/cast-and-world.md; use the brief's castIdeas / worldIdeas / libraryItems images, invent the rest by meaning), write the story (every scene gets a "note"; say as {"en","ru"} for each language in the brief; copy the brief's "format", "look" and "arc" (unless "auto") into story.json, and "music" unless it is "auto" ("none" → "music": false)), then run \`node app/bridge.mjs storyboard ${id}\` and look at the sheet it prints; fix obvious problems once. Do not render the final video — the app does that after the user approves.`;
  const log = createWriteStream(path.join(jobDir(id), 'claude.log'), { flags: 'a' });
  const p = spawn('claude', ['-p', '--permission-mode', 'acceptEdits', '--allowedTools', 'Read', 'Write', 'Edit', 'Glob', 'Grep', 'Bash(node:*)'],
    { cwd: STUDIO, shell: process.platform === 'win32', env: { ...process.env } });
  running.set(id, p);
  p.stdin.end(prompt);
  p.stdout.pipe(log); p.stderr.pipe(log);
  setStatus(id, 'storyboarding', 'Claude CLI пишет раскадровку');
  p.on('exit', code => { running.delete(id); autoRenderWhenReady(id); cliExit(id, code); });
  return true;
}

function startClaudeMotion(id, brief, feedback) {
  const st = MOTION_STYLES[brief.look], ms = skillDir('motion-studio'), proj = path.join(MEDIA_ROOT, id);
  if (!ms) { setStatus(id, 'error', 'Скилл motion-studio не найден', { error: 'install the motion-studio skill (tvhead plugin 2.14+)' }); return false; }
  const extra = st.skills.filter(x => x !== 'motion-studio').map(x => skillDir(x)).filter(Boolean);
  const steps = feedback
    ? `The user sent storyboard feedback: "${feedback}". The project already exists in ${proj}: apply the feedback there (script, scenes, re-voice changed lines), then continue from step 4.`
    : `1. node app/bridge.mjs claim ${id}
2. node app/bridge.mjs motion-init ${id}
3. In ${proj}: write tools/script.mjs for this topic (keep the style's scene ids and structure; hook in the first line; CTA at the end; numbers only from code or real data), check tools/voice.mjs uses the brief language and voices[language] (respect a custom voice; Russian default is 48ec28a45588422b977a86460c11977f), run npm run voice, npm run asr (fix pronunciation in say and re-voice if needed), npm run music, adapt the scene components so every on-screen text matches the new script (keep text in the safe zone).`;
  const prompt = `You are processing a job from the tvhead studio app (${STUDIO}). Use the skill(s) ${st.skills.join(', ')}: read ${ms}/SKILL.md${extra.map(d => ' and ' + d + '/SKILL.md').join('')}. Work without asking questions.
Job id: ${id}. Brief: ${path.join(jobDir(id), 'brief.json')} — topic, languages (narrate in the first one), duration in seconds, notes, castIdeas, worldIdeas, libraryItems (their images are in ${path.join(jobDir(id), 'refs')}: Read every image). Style: "${st.style}" — ${st.label}.
${steps}
4. npx tsc --noEmit -p . ; npm run stills -- <one frame per scene>; Read out/stills/sheet.jpg and fix obvious problems once.
5. Write ${path.join(jobDir(id), 'motion.json')} as {"title": "...", "scenes": [{"id": "<scene id>", "note": "one line: what is on screen"}]} (keep other keys if the file exists), then run: node app/bridge.mjs motion-ready ${id} "${proj}"
Do not run npm run render or deliver: the app does that after the user approves.`;
  const log = createWriteStream(path.join(jobDir(id), 'claude.log'), { flags: 'a' });
  mkdirSync(MEDIA_ROOT, { recursive: true });
  const dirs = [MEDIA_ROOT, ms, ...extra].flatMap(d => ['--add-dir', d]);
  const tools = ['Read', 'Write', 'Edit', 'Glob', 'Grep', 'Bash(node:*)', 'Bash(npm:*)', 'Bash(npx:*)', 'Bash(bash:*)', 'Bash(ffmpeg:*)', 'Bash(ffprobe:*)', 'Bash(cp:*)', 'Bash(ls:*)', 'Bash(mkdir:*)', 'Bash(cd:*)'];
  const p = spawn('claude', ['-p', '--permission-mode', 'acceptEdits', ...dirs, '--allowedTools', ...tools], { cwd: STUDIO, shell: process.platform === 'win32', env: { ...process.env } });
  running.set(id, p);
  p.stdin.end(prompt); p.stdout.pipe(log); p.stderr.pipe(log);
  setStatus(id, 'storyboarding', feedback ? 'Claude вносит правки' : 'Claude пишет сценарий, озвучивает и собирает кадры');
  p.on('exit', code => { running.delete(id); autoRenderWhenReady(id); cliExit(id, code); });
  return true;
}

// the CLI stopped: not logged in → give the job to the chat session (bridge wait) instead of failing it
let CLI_LOGIN = null;   // null = unknown, true/false from `claude auth status` (re-checked every minute) or a failed run
function checkCliLogin() {
  if (!HAS_CLAUDE_CLI) return;
  const p = spawn('claude', ['auth', 'status'], { shell: process.platform === 'win32', windowsHide: true }); let out = '';
  p.stdout.on('data', d => out += d); p.on('exit', () => { try { CLI_LOGIN = !!JSON.parse(out).loggedIn; } catch {} });
  p.on('error', () => {});
}
setInterval(checkCliLogin, 60000);
function cliExit(id, code) {
  const j = getJob(id); if (!j || j.status !== 'storyboarding') return;
  let tail = ''; try { tail = readFileSync(path.join(jobDir(id), 'claude.log'), 'utf8').slice(-4000); } catch {}
  if (/not logged in|please run \/login|invalid api key|authentication/i.test(tail)) {
    CLI_LOGIN = false;
    const b = readJson(path.join(jobDir(id), 'brief.json')); if (b) { b.engine = 'session'; writeJson(path.join(jobDir(id), 'brief.json'), b); }
    return setStatus(id, 'brief', 'Claude CLI не вошёл в аккаунт — бриф ждёт Claude в чате', { brief: { ...j.brief, engine: 'session' }, notice: 'cli_login' });
  }
  CLI_LOGIN = true;
  setStatus(id, 'error', 'Claude CLI завершился без раскадровки', { error: `exit ${code}, see claude.log` });
}

// ─── theme thumbnails (rendered once with the real engine) ─────────────────────────────────────
async function ensureThumbs() {
  const dir = path.join(STUDIO, 'app', 'thumbs'); mkdirSync(dir, { recursive: true });
  for (const name of Object.keys(THEMES)) {
    const out = path.join(dir, `${name}.png`); if (existsSync(out)) continue;
    const ep = `_theme_${name}`, epd = path.join(EPISODES, ep); mkdirSync(epd, { recursive: true });
    writeJson(path.join(epd, 'story.json'), { theme: name, transition: 'cut', ...(name === 'garage' ? { look: 'cartoon', set: 'garage' } : {}), ...({ desk: { look: 'desk3d' }, noir: { look: 'noir', set: 'motel' }, dota: { look: 'dota', set: 'lane' }, blocks: { look: 'blocks', set: 'baseplate' }, pixel: { look: 'pixel', set: 'pixelworld' }, comic: { look: 'comic', set: 'skyline' }, underground: { look: 'underground', set: 'cutaway' }, marker: { look: 'marker', set: 'sheet' } }[name] || {}), scenes: [{ say: 'Hello there, this is a style preview.', layout: 'lineup', count: 3,
      props: [{ type: 'heart', x: 1060, y: 190, scale: .8 }, { type: 'text', text: name, x: 300, y: 150, size: 64, enter: 'none' }] }] });
    await new Promise(r => spawn(process.execPath, [path.join(STUDIO, 'make.mjs'), ep, '--stills', '2.4', '--offline', '--lang', 'en'], { cwd: STUDIO, stdio: 'ignore' }).on('exit', r));
    const still = path.join(epd, 'build', 'en', 'stills', 's_000.png');
    if (existsSync(still)) spawnSync('ffmpeg', ['-y', '-v', 'error', '-i', still, '-vf', 'scale=480:-1', out]);
    rmSync(epd, { recursive: true, force: true });
  }
}

let voiceCache = {};
async function voices(lang, q) {
  const key = lang; let items = voiceCache[key]?.t > Date.now() - 600000 ? voiceCache[key].items : null;
  if (!items) {
    const j = await (await fetch(`https://api.fish.audio/model?page_size=100&language=${lang}&sort_by=task_count`, { signal: AbortSignal.timeout(15000) })).json();
    items = (j.items || []).map(m => ({ id: m._id, title: m.title, tags: (m.tags || []).slice(0, 8), uses: m.task_count }));
    voiceCache[key] = { t: Date.now(), items };
  }
  const ws = String(q || 'narration').toLowerCase().split(/\s+/).filter(Boolean);
  return items.filter(v => ws.every(w => `${v.title} ${v.tags.join(' ')}`.toLowerCase().includes(w))).slice(0, 30);
}

// 3.0: an approved plan (lib/ideation.js), motion references (app/refs.mjs) and the style pack travel inside the brief
const clip = (v, n) => String(v ?? '').slice(0, n);
function planFields(b) {
  const out = {};
  if (b.plan && typeof b.plan === 'object' && JSON.stringify(b.plan).length < 80000) out.plan = b.plan;
  if (Array.isArray(b.references) && b.references.length) out.references = b.references.slice(0, 8).map(r => ({ id: clip(r.id, 120), title: clip(r.title, 200), author: clip(r.author, 80), url: clip(r.url, 300), poster: clip(r.poster, 300),
    tags: Array.isArray(r.tags) ? r.tags.slice(0, 12).map(x => clip(x, 40)) : [], prompt: clip(r.prompt, 8000), keep: clip(r.keep, 1000) }));
  if (b.pack && typeof b.pack === 'object') out.pack = { id: clip(b.pack.id, 80), title: clip(b.pack.title, 120) };
  if (b.planId) out.planId = clip(b.planId, 80);
  return out;
}
// what a feature module gets: the request, helpers and the shared process table
const ctx = (req, res, url) => ({ req, res, url, p: url.pathname, M: req.method, send, body: () => body(req), serveAbs: f => serveAbs(req, res, f), running, onReady: autoRenderWhenReady, STUDIO, VERSION });

// ─── HTTP ────────────────────────────────────────────────────────────────────────────────────
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'), p = url.pathname, M = req.method;
  try {
    if (M === 'GET' && (p === '/' || p === '/index.html')) return serveFile(req, res, 'app/ui/index.html');
    if (M === 'GET' && p === '/ui/presenter-art.js') return send(res, 200, readFileSync(path.join(STUDIO, 'engine', 'presenter.js')), 'text/javascript; charset=utf-8');
    if (M === 'GET' && p.startsWith('/ui/')) return serveFile(req, res, 'app' + p);
    if (M === 'GET' && p.startsWith('/files/')) return serveFile(req, res, p.slice(7));
    for (const f of FEATURES) if (f.route && await f.route(ctx(req, res, url))) return;
    if (M === 'GET' && p === '/api/status') {
      const jobs = listJobs();
      return send(res, 200, { ok: true, version: VERSION, studio: STUDIO, tts: provider() || null, claude: { watching: claudeWatching(), cli: HAS_CLAUDE_CLI, cliLogin: CLI_LOGIN }, codex: codexStatus(), ideation: !!process.env.OPENROUTER_API_KEY,
        defaults: { voices: { en: defaultVoice("en"), ru: defaultVoice("ru") } }, counts: Object.fromEntries(['brief', 'storyboarding', 'storyboard', 'revise', 'rendering', 'done', 'error'].map(s => [s, jobs.filter(j => j.status === s).length])) });
    }
    if (M === 'GET' && p === '/api/production') return send(res, 200, { types: PRESENTER_TYPES, palettes: PRESENTER_PALETTES,
      presenters: listLibrary().filter(card => card.kind === 'character' && (card.presenter || card.images?.length)) });
    if (M === 'GET' && p === '/api/looks') return send(res, 200, { looks: [...Object.entries(LOOKS).map(([id, l]) => ({ id, label: l.label, theme: l.theme, music: l.music, family: 'tvhead', category: l.category || (['blocks', 'pixel', 'dota', 'underground'].includes(id) ? 'game' : ['beanie', 'stick', 'cozy', 'history', 'prehistoric', 'cartoon'].includes(id) ? 'story' : 'graphic'), formats: ['16:9', '9:16'] })), ...Object.entries(MOTION_STYLES).map(([id, l]) => ({ id, label: l.label, theme: null, music: l.music, family: 'motion', category: 'motion', formats: ['9:16'], available: Boolean(skillDir('motion-studio')) }))], music: Object.keys(MUSIC_PRESETS), media: MEDIA_ROOT });
    if (M === 'GET' && p === '/api/media') return send(res, 200, { root: MEDIA_ROOT, items: listMedia() });
    const mm = p.match(/^\/(?:api\/)?media\/([0-9a-f]{12})(\/thumb)?$/);
    if (M === 'GET' && mm) return mm[2] ? serveAbs(req, res, await mediaThumb(mm[1])) : serveAbs(req, res, mediaPath(mm[1]));
    if (M === 'GET' && p === '/api/themes') return send(res, 200, Object.entries(THEMES).map(([id, t]) => ({ id, label: t.label, paper: t.paper, ink: t.ink, accent: t.accent,
      thumb: existsSync(path.join(STUDIO, 'app', 'thumbs', `${id}.png`)) ? `/files/app/thumbs/${id}.png` : null })));
    if (M === 'GET' && p === '/api/voices') return send(res, 200, await voices(url.searchParams.get('lang') || 'en', url.searchParams.get('q')));
    if (M === 'GET' && p === '/api/library') return send(res, 200, listLibrary());
    if (M === 'GET' && p === '/api/parts') return send(res, 200, url.searchParams.get('lang') === 'en' ? PARTS_EN : PARTS);
    if (M === 'POST' && p === '/api/library') return send(res, 200, addLibraryItem(await body(req)));
    const lm = p.match(/^\/api\/library\/([\w-]+)(?:\/(delete))?$/);
    if (M === 'POST' && lm) return send(res, 200, lm[2] ? { ok: deleteLibraryItem(lm[1]) } : updateLibraryItem(lm[1], await body(req)));
    if (M === 'POST' && p === '/api/shutdown') { send(res, 200, { ok: true }); setTimeout(bye, 200); return; }
    if (M === 'GET' && p === '/api/jobs') return send(res, 200, listJobs().map(j => ({ id: j.id, status: j.status, topic: j.brief?.topic, languages: j.brief?.languages, createdAt: j.createdAt, updatedAt: j.updatedAt, progress: j.progress })));
    const m = p.match(/^\/api\/jobs\/([\w-]+)(?:\/(\w+))?$/);
    if (M === 'POST' && p === '/api/jobs') {
      const b = await body(req);
      if (!String(b.topic || '').trim()) return send(res, 400, { error: 'A topic is required', code: 'topic_required' });
      if (b.engine === 'codex' && !HAS_CODEX_CLI) return send(res, 400, { error: 'Codex CLI is unavailable. Export the brief for Codex Desktop.', code: 'no_codex' });
      if (b.engine === 'codex' && b.codexModel && !validCodexModel(b.codexModel)) return send(res, 400, { error: 'Unknown Codex model', code: 'bad_model' });
      let langs = (Array.isArray(b.languages) ? b.languages : ['en']).filter(l => ['en', 'ru'].includes(l));
      const look = Object.hasOwn(LOOKS, b.look) || isMotionLook(b.look) ? b.look : 'doodle';
      if (isMotionLook(b.look)) langs = langs.slice(0, 1);   // motion reels are voiced in one language
      langs = [...new Set(langs.length ? langs : ['en'])];
      const production = prepareProduction(b.production, langs, isMotionLook(look));
      const brief = { ...(production ? { production: production.settings } : {}), topic: String(b.topic).trim().slice(0, 12000), languages: langs.length ? langs : ['en'], format: b.format === '9:16' || isMotionLook(b.look) ? '9:16' : '16:9', duration: Math.min(300, Math.max(15, +b.duration || 60)),
        theme: Object.hasOwn(THEMES, b.theme) || b.theme === 'reference' ? b.theme : LOOKS[look]?.theme || 'paper',
        voices: Object.fromEntries((langs.length ? langs : ['en']).map(lang => [lang, typeof b.voices?.[lang] === 'string' && b.voices[lang].trim() || defaultVoice(lang)])), notes: String(b.notes || '').slice(0, 4000),
        arc: ['heartbeat', 'payoff'].includes(b.arc) ? b.arc : 'auto', look, family: isMotionLook(b.look) ? 'motion' : 'tvhead', music: MUSIC_PRESETS[b.music] || b.music === 'none' ? b.music : 'auto',
        captions: !!b.captions, autoRender: !!b.autoRender, engine: b.engine === 'codex' ? 'codex' : b.engine === 'session' || !HAS_CLAUDE_CLI ? 'session' : 'cli',
        ...(b.engine === 'codex' && validCodexModel(b.codexModel) ? { codexModel: b.codexModel } : {}),
        castIdeas: String(b.castIdeas || '').slice(0, 3000), worldIdeas: String(b.worldIdeas || '').slice(0, 3000), invent: b.invent !== false, uiLang: b.uiLang === 'ru' ? 'ru' : 'en', ...planFields(b) };
      let job;
      try { job = createJob(brief, Array.isArray(b.refs) ? b.refs.slice(0, 8) : [], production?.save); }
      finally { production?.cleanup(); }
      if (Array.isArray(b.library) && b.library.length) {   // chosen library cards → copied into the job, snapshot in the brief
        const items = attachToJob(job.id, b.library.slice(0, 12)), file = path.join(jobDir(job.id), 'brief.json'), br = readJson(file);
        br.libraryItems = items; writeJson(file, br); const j = getJob(job.id); j.brief = br; saveJob(j);
      }
      if (brief.engine === 'cli' && CLI_LOGIN === false) { const bf = path.join(jobDir(job.id), 'brief.json'), br = readJson(bf); br.engine = 'session'; writeJson(bf, br); const jj = getJob(job.id); jj.brief = br; jj.notice = 'cli_login'; saveJob(jj); }
      else if (brief.engine === 'cli' || brief.engine === 'codex') startClaudeCli(job.id);
      return send(res, 200, getJob(job.id));
    }
    if (m) {
      const [, id, action] = m, job = getJob(id);
      if (!job) return send(res, 404, { error: 'No such job', code: 'job_not_found' });
      if (M === 'GET' && !action) return send(res, 200, { ...job, storyboard: job.brief?.family === 'motion' ? motionBoard(id) : storyboard(id, ['en', 'ru'].includes(url.searchParams.get('ui')) ? url.searchParams.get('ui') : null), running: running.has(id) });
      if (M === 'POST' && action === 'compare') {
        const input = await body(req);
        return send(res, 200, await compareScene(id, input.scene ?? 0, running));
      }
      if (M === 'POST' && action === 'choosevariant') {
        const input = await body(req);
        const updated = chooseComparison(id, input, running);
        restill(id);
        return send(res, 200, updated);
      }
      if (M === 'POST' && action === 'approve') {
        if (job.status !== 'storyboard' && job.status !== 'rendering') return send(res, 409, { error: 'Storyboard is not ready to render', code: 'busy' });
        return send(res, 200, job.brief?.family === 'motion' ? startMotionRender(id, running) : startRender(id));
      }
      if (M === 'POST' && action === 'feedback') {
        const b = await body(req), text = String(b.text || '').trim();
        if (getJob(id)?.status !== 'storyboard' || running.has(id)) return send(res, 409, { error: 'Storyboard is not ready for revisions', code: 'busy' });
        if (!text) return send(res, 400, { error: 'The notes are empty', code: 'empty_feedback' });
        if (b.target !== undefined && b.target !== 'codex') return send(res, 400, { error: 'Unknown revision target', code: 'bad_target' });
        if (b.target === 'codex' && !HAS_CODEX_CLI) return send(res, 503, { error: 'Codex CLI is unavailable', code: 'no_codex' });
        job.feedback = [...(job.feedback || []), { t: new Date().toISOString(), text }]; saveJob(job);
        setStatus(id, 'revise', job.brief?.uiLang === 'ru' ? 'Правки отправлены' : 'Revision sent');
        if (b.target === 'codex') {
          setJobEngine(id, 'codex');
          startCodexCli(id, text, { running, onReady: autoRenderWhenReady });
        } else if (job.brief?.engine === 'cli' || job.brief?.engine === 'codex') startClaudeCli(id, text);
        return send(res, 200, getJob(id));
      }
      if (M === 'POST' && action === 'narration') {   // inline narration edits from the storyboard: { scenes: [{ i, say: { en, ru } }] }
        const b = await body(req), file = path.join(jobDir(id), 'story.json'), story = readJson(file);
        if (!story) return send(res, 400, { error: 'This job has no story.json yet', code: 'no_story' });
        if (job.status !== 'storyboard' || running.has(id)) return send(res, 409, { error: 'Storyboard is busy', code: 'busy' });
        const langs = job.brief?.production && job.brief.languages?.length ? job.brief.languages : storyLanguages(story);
        const edits = Array.isArray(b.scenes) ? b.scenes : [];
        const presenter = (job.brief?.production || story.production)?.presenter;
        if (edits.some(e => e?.presenterAction !== undefined &&
            (!presenter?.source || presenter.source === 'none' || !PRESENTER_ACTIONS.includes(e.presenterAction)))) {
          return send(res, 400, { error: 'Choose a valid action for the configured presenter', code: 'presenter_action' });
        }
        for (const e of edits) {
          const scene = Number.isInteger(e?.i) && story.scenes[e.i];
          if (!scene) continue;
          if (e.presenterAction === 'auto') delete scene.presenterAction;
          else if (e.presenterAction) scene.presenterAction = e.presenterAction;
          if (e.say) scene.say = Object.fromEntries(langs.map(l => [l, typeof e.say[l] === 'string' ? e.say[l].slice(0, 1000) : localize(scene.say, l)]));
          if (e.cards && LOOKS[job.brief?.look || story.look]?.template) {
            const cards = Object.fromEntries(langs.map(lang => {
              const card = localize(scene.card, lang) || {};
              return [lang, sceneCard({ card: { ...card, ...e.cards[lang] } }, '')];
            }));
            const visual = scene.card?.visual;
            if (visual && langs.some(lang => e.cards[lang]?.visual)) {
              scene.card.visual = Object.fromEntries(langs.map(lang => {
                const current = sceneVisual(localize(visual, lang));
                const edits = e.cards[lang]?.visual;
                if (!current || !edits) return [lang, localize(visual, lang)];
                const edited = { ...current, value: edits.value ?? current.value, label: edits.label ?? current.label, lines: edits.lines ?? current.lines };
                return [lang, sceneVisual(edited) || current];
              }));
            }
            scene.card = { ...scene.card, ...Object.fromEntries(['title', 'detail', 'kicker', 'items'].map(key =>
              [key, Object.fromEntries(langs.map(lang => [lang, cards[lang][key]]))])) };
          }
        }
        writeJson(file, story); setStatus(id, 'storyboarding', 'Сцены обновлены, перерисовываю кадры'); restill(id);
        return send(res, 200, getJob(id));
      }
      if (M === 'POST' && action === 'retry') {
        if (job.status !== 'error' || running.has(id)) return send(res, 200, getJob(id));
        const latest = job.history?.findLast(entry => entry.status !== 'error');
        const feedback = job.feedback?.at(-1)?.text;
        const hasBoard = job.brief?.family === 'motion' ? !!motionBoard(id) : !!storyboard(id);
        const authoring = !hasBoard || ['brief', 'storyboarding', 'revise'].includes(latest?.status);
        const retryRevision = authoring && Boolean(feedback);
        setStatus(id, retryRevision ? 'revise' : authoring ? 'brief' : 'storyboard', 'Повтор', { error: null });
        if (authoring && (job.brief?.engine === 'codex' || job.brief?.engine === 'cli')) startClaudeCli(id, retryRevision ? feedback : undefined);
        return send(res, 200, getJob(id));
      }
      if (M === 'POST' && action === 'cancel') { const pr = running.get(id); if (pr) pr.kill(); setStatus(id, 'error', 'Остановлено пользователем', { error: 'cancelled' }); return send(res, 200, getJob(id)); }
    }
    send(res, 404, { error: 'not found' });
  } catch (e) { send(res, e.code ? 400 : 500, { error: e.message, code: e.code }); }
});

server.on('error', e => { console.error(e.code === 'EADDRINUSE' ? `port ${PORT} is busy — the app is probably already running: http://localhost:${PORT}` : e.message); process.exit(1); });
server.listen(PORT, '127.0.0.1', () => {
  const url = `http://localhost:${PORT}`;
  writeJson(APP_STATE, { pid: process.pid, port: PORT, url, startedAt: new Date().toISOString(), version: VERSION });
  console.log(`tvhead studio → ${url}\n  TTS: ${provider() || 'no key (narration will be silent)'} · Claude CLI: ${HAS_CLAUDE_CLI ? 'yes' : 'no'}\n  Claude session: run "node app/bridge.mjs wait" (the skill does this) — the header shows when Claude is listening.`);
  if (process.argv.includes('--open')) spawn(process.platform === 'win32' ? 'cmd' : process.platform === 'darwin' ? 'open' : 'xdg-open', process.platform === 'win32' ? ['/c', 'start', '', url] : [url], { stdio: 'ignore', detached: true }).unref();
  ensureThumbs().catch(e => console.warn('thumbs:', e.message));
  checkCliLogin();
  try { const n = seedLibrary(); if (n) console.log(`  library: +${n} built-in cards`); } catch (e) { console.warn('seed:', e.message); }
  console.log(`  videos: ${MEDIA_ROOT}`);
  setTimeout(() => { try { warmThumbs(); } catch (e) { console.warn('thumbs:', e.message); } }, 1500);
  for (const f of FEATURES) Promise.resolve().then(() => f.init?.({ STUDIO, running, VERSION })).catch(e => console.warn('feature init:', e.message));
});
const bye = () => { for (const f of FEATURES) try { f.dispose?.(); } catch {} try { if (readJson(APP_STATE)?.pid === process.pid) unlinkSync(APP_STATE); } catch {} process.exit(0); };
process.on('SIGINT', bye); process.on('SIGTERM', bye);
