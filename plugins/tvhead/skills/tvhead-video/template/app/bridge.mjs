#!/usr/bin/env node
// Claude ↔ app bridge. Works on the job files directly (the server does not have to be running for most commands).
//   node app/bridge.mjs status                 is the app running? key? jobs waiting for Claude
//   node app/bridge.mjs wait [--timeout 1800]  block until a brief/revision is waiting, print it as JSON, exit 0 (exit 2 on timeout).
//                                              While waiting it keeps .claude-heartbeat fresh → the app header shows "Claude на связи".
//   node app/bridge.mjs show <id>              job + brief + feedback + absolute paths of reference images
//   node app/bridge.mjs claim <id>             mark "Claude is writing the storyboard"
//   node app/bridge.mjs storyboard <id>        validate story.json, render the storyboard stills, hand it to the user for review
//                                              (or straight to render when the brief has autoRender)
//   node app/bridge.mjs render <id>            start the final render (through the app if it runs, else directly)
//   node app/bridge.mjs fail <id> "message"    report a problem to the user
//   node app/bridge.mjs motion-ready <id> <project>   motion-studio job: copy out/stills/sheet.jpg + timeline into the job,
//                                              hand the storyboard to the user (or render right away with autoRender)
import './env.mjs';
import { spawnSync, spawn } from 'node:child_process';
import { existsSync, writeFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { STUDIO, HEARTBEAT, getJob, setStatus, listJobs, appState, claudeWatching, jobDir, readJson } from './jobs.mjs';
import { storyLanguages } from '../lib/story.mjs';
import { templateReview } from '../lib/production.mjs';
import { MOTION_STYLES, MEDIA_ROOT, skillDir, bootstrapMotion, motionReady } from './motion.mjs';

const [cmd, id, ...rest] = process.argv.slice(2);
const out = o => console.log(JSON.stringify(o, null, 2));
const die = (m, code = 1) => { console.error(`✗ ${m}`); process.exit(code); };
const need = () => { if (!id) die(`usage: bridge.mjs ${cmd} <id>`); const j = getJob(id); if (!j) die(`no job "${id}"`); return j; };
const beat = () => writeFileSync(HEARTBEAT, String(Date.now()));
const pending = () => listJobs().filter(j => (!j.brief?.engine || j.brief.engine === 'session') && ['brief', 'revise'].includes(j.status)).reverse();   // oldest first

function details(j) {
  const dir = jobDir(j.id);
  return { id: j.id, status: j.status, dir, brief: readJson(path.join(dir, 'brief.json')), feedback: j.feedback || [],
    refs: existsSync(path.join(dir, 'refs')) ? readdirSync(path.join(dir, 'refs')).filter(f => f !== 'library').map(f => path.join(dir, 'refs', f)) : [],
    // the user's cast & world ideas: library cards (absolute image paths — Read them) + free-text ideas
    castAndWorld: (() => {
      const b = readJson(path.join(dir, 'brief.json')) || {};
      return { castIdeas: b.castIdeas || '', worldIdeas: b.worldIdeas || '', inventTheRest: b.invent !== false,
        library: (b.libraryItems || []).map(it => ({ ...it, images: it.images.map(f => path.join(dir, f)) })),
        how: 'design story "characters" and scene "set"/"weather" from these (references/cast-and-world.md); invent what is missing by the meaning of the topic' };
    })(),
    motion: MOTION_STYLES[j.brief?.look] ? { style: MOTION_STYLES[j.brief.look].style, skills: MOTION_STYLES[j.brief.look].skills, project: path.join(MEDIA_ROOT, j.id),
      skillDir: skillDir('motion-studio'),
      how: `motion-studio job: claim → node app/bridge.mjs motion-init ${j.id} → script, voice, asr, music, scenes, stills → write ${path.join(dir, 'motion.json')} {title, scenes:[{id, note}]} → node app/bridge.mjs motion-ready ${j.id} "${path.join(MEDIA_ROOT, j.id)}". Do not render: the app renders after approval.` } : null,
    story: existsSync(path.join(dir, 'story.json')) ? path.join(dir, 'story.json') : null,
    next: j.status === 'revise' ? `apply the latest feedback to story.json, then: node app/bridge.mjs storyboard ${j.id}` : `node app/bridge.mjs claim ${j.id}  → write ${path.join(dir, 'story.json')} → node app/bridge.mjs storyboard ${j.id}` };
}

async function api(pathname, method = 'GET') {
  const s = appState(); if (!s) return null;
  try { const r = await fetch(s.url + pathname, { method, signal: AbortSignal.timeout(5000) }); return r.ok ? r.json() : null; } catch { return null; }
}

switch (cmd) {
  case 'status': {
    const s = appState(), st = s ? await api('/api/status') : null;
    out({ app: s ? { running: true, url: s.url, since: s.startedAt } : { running: false, start: 'node app/server.mjs --open  (or start-app.cmd / start-app.sh)' },
      tts: st?.tts ?? null, claudeListening: claudeWatching(),
      waiting: pending().map(j => ({ id: j.id, status: j.status, topic: j.brief?.topic, languages: j.brief?.languages })),
      recent: listJobs().slice(0, 6).map(j => ({ id: j.id, status: j.status, topic: j.brief?.topic })) });
    break;
  }
  case 'wait': {
    const ti = rest.indexOf('--timeout'), limit = (ti >= 0 ? +rest[ti + 1] : +(id === '--timeout' ? rest[0] : 1800)) * 1000, t0 = Date.now();
    while (true) {
      beat();
      const p = pending();
      if (p.length) { out(details(p[0])); process.exit(0); }
      if (Date.now() - t0 > limit) die('no brief arrived (timeout) — run wait again to keep listening', 2);
      await new Promise(r => setTimeout(r, 2000));
    }
  }
  case 'show': out(details(need())); break;
  case 'motion-init': {
    const j = need();
    try { console.log(bootstrapMotion(j.id, j.brief?.look)); } catch (error) { die(error.message); }
    break;
  }
  case 'claim': { const j = need(); setStatus(j.id, 'storyboarding', j.brief?.uiLang === 'ru' ? 'Пишу раскадровку' : 'Writing storyboard'); if (!j.brief?.engine || j.brief.engine === 'session') beat(); console.log(`claimed ${j.id} → write ${path.join(jobDir(j.id), 'story.json')}`); break; }
  case 'storyboard': {
    const j = need(), file = path.join(jobDir(j.id), 'story.json');
    const story = readJson(file); if (!story) die(`${file} missing or not valid JSON`);
    const brief = readJson(path.join(jobDir(j.id), 'brief.json')) || {};
    if (brief.format && !story.format) { story.format = brief.format; writeFileSync(file, JSON.stringify(story, null, 2)); console.log(`story.format ← brief (${brief.format})`); }
    const lang = (brief.production && brief.languages?.[0]) || storyLanguages(story)[0];
    setStatus(j.id, 'storyboarding', 'Рисую кадры раскадровки');
    const r = spawnSync(process.execPath, [path.join(STUDIO, 'make.mjs'), j.id, '--stills', 'auto', '--lang', lang], { cwd: STUDIO, encoding: 'utf8' });
    process.stdout.write(r.stdout); process.stderr.write(r.stderr);
    if (r.status !== 0) { setStatus(j.id, 'error', 'Раскадровка не собралась', { error: (r.stderr || r.stdout).split('\n').filter(Boolean).pop() }); die('stills failed'); }
    const warnings = (r.stdout + r.stderr).split('\n').filter(l => /story:|warn/i.test(l));
    const sheet = path.join(jobDir(j.id), 'build', lang, 'sheet.png');
    if (story.characters || story.set || story.scenes.some(s => s.set)) {   // model sheet of the cast + environments for the app
      const c = spawnSync(process.execPath, [path.join(STUDIO, 'make.mjs'), j.id, '--cast', '--offline'], { cwd: STUDIO, encoding: 'utf8' });
      console.log(c.status === 0 ? `cast sheet: ${path.join(jobDir(j.id), 'build', 'cast', 'sheet.png')} (Read it too)` : `(cast sheet failed: ${(c.stderr || c.stdout).trim().split('\n').pop()})`);
    }
    if (getJob(id)?.error === 'cancelled') die('Job cancelled');
    setStatus(id, 'storyboard', 'Раскадровка готова — проверь и нажми «Рендерить»', { error: null });
    const review = templateReview(story, brief);
    if (review.length) console.log('Visual checks require review: ' + JSON.stringify(review));
    if (j.brief?.autoRender && !review.length) {
      const viaApp = await api(`/api/jobs/${j.id}/approve`, 'POST');
      if (!viaApp) { setStatus(j.id, 'rendering', 'Рендер запущен'); spawn(process.execPath, [path.join(STUDIO, 'make.mjs'), j.id], { cwd: STUDIO, detached: true, stdio: 'ignore' }).unref(); }
      console.log(`Storyboard ready. Automatic render starts when Studio releases the authoring job. Sheet: ${sheet}`);
    } else {
      console.log(`storyboard ready for review in the app. Look at the sheet yourself first: ${sheet}`);
    }
    if (warnings.length) console.log('warnings:\n  ' + warnings.join('\n  '));
    break;
  }
  case 'render': {
    const j = need();
    const viaApp = await api(`/api/jobs/${j.id}/approve`, 'POST');
    if (viaApp) { console.log(`rendering in the app: ${appState().url}`); break; }
    if (j.brief?.family === 'motion') die('motion jobs render through the app: start it (node app/server.mjs --open) and press Render');
    setStatus(j.id, 'rendering', 'Рендер запущен из Claude');
    const r = spawnSync(process.execPath, [path.join(STUDIO, 'make.mjs'), j.id], { cwd: STUDIO, stdio: 'inherit' });
    setStatus(j.id, r.status === 0 ? 'done' : 'error', r.status === 0 ? 'Видео готово' : 'Рендер упал');
    break;
  }
  case 'motion-ready': {
    const j = need();
    let m; try { m = motionReady(j.id, rest[0]); } catch (e) { setStatus(j.id, 'error', 'Раскадровка не собралась', { error: e.message }); die(e.message); }
    if (getJob(id)?.error === 'cancelled') die('Job cancelled');
    setStatus(id, 'storyboard', 'Раскадровка готова — проверь и нажми «Рендерить»', { error: null });
    if (j.brief?.autoRender) {
      const viaApp = await api(`/api/jobs/${j.id}/approve`, 'POST');
      console.log(viaApp?.status === 'rendering' ? 'storyboard ready, autoRender → rendering in the app' : 'storyboard ready; start the app to render (autoRender needs the app)');
    } else {
      console.log(`storyboard ready for review in the app: ${m.scenes.length} scenes, ${m.duration} s, project ${m.project}`);
    }
    break;
  }
  case 'fail': { const j = need(); setStatus(j.id, 'error', rest.join(' ') || 'Ошибка', { error: rest.join(' ') }); break; }
  default: console.log(readFileSync0());
}
function readFileSync0() { return `usage: node app/bridge.mjs status | wait [--timeout s] | show <id> | claim <id> | storyboard <id> | motion-init <id> | motion-ready <id> <project> | render <id> | fail <id> "msg"`; }
