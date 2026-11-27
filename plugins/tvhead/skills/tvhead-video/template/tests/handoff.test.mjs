// Handoff: prompts for both executors, the exported package, and the Codex CLI lifecycle with a fake executable (no network, no real Codex run).
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdirSync, readFileSync, writeFileSync, rmSync, readdirSync, chmodSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import path from 'node:path';
import { STUDIO, EPISODES, getJob, writeJson } from '../app/jobs.mjs';
import { buildPrompt, exportPackage, startCodexCli, planMarkdown, codexArgs, DOCS } from '../lib/handoff.js';

const rand = () => randomBytes(4).toString('hex');
const made = [], fakes = [];
const BRIEF = { topic: 'Why batteries fade', languages: ['en', 'ru'], format: '9:16', duration: 45, look: 'noir', family: 'tvhead', theme: 'noir', music: 'none', arc: 'heartbeat', captions: true, voices: { ru: 'voice123' }, uiLang: 'en', engine: 'session',
  plan: { angle: 'A battery is a hotel that loses rooms', hook: 'Your phone lies about 100 percent',
    structure: [{ beat: 'hook', seconds: 5, pace: 'fast', say: 'Your phone lies to you every morning.', visual: 'a hotel sign with flickering letters' }, { beat: 'mechanism', seconds: 20, pace: 'steady', say: 'Each charge closes a room | forever.', visual: 'doors bricked up one by one' }],
    rhythm: 'fast, slow, fast', ending: 'the last guest switches off the light', risks: ['do not quote exact percentages'] },
  references: [{ id: 'r1', title: 'Hotel tracking shot', url: 'https://example.com/ref1', prompt: 'slow dolly along a corridor', keep: 'the corridor rhythm', tags: ['dolly'] }], pack: { id: 'p1', title: 'Night pack' } };

function fakeJob(extra = {}) {
  const id = `_test-handoff-${rand()}`, dir = path.join(EPISODES, id), t = new Date().toISOString(), brief = { ...BRIEF, ...extra, refs: [], createdAt: t };
  mkdirSync(path.join(dir, 'refs'), { recursive: true });
  writeJson(path.join(dir, 'brief.json'), brief);
  writeJson(path.join(dir, 'job.json'), { id, status: 'brief', createdAt: t, brief, history: [] });
  made.push(id);
  return id;
}
// a stand-in for the codex executable: reads the prompt from stdin and behaves as FAKE_CODEX says
function fakeCodex() {
  const dir = path.join(STUDIO, 'tests', '.tmp', `codex-${rand()}`); mkdirSync(dir, { recursive: true }); fakes.push(dir);
  writeFileSync(path.join(dir, 'fake.mjs'), `import { writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
let s = ''; for await (const c of process.stdin) s += c;
const id = (s.match(/Job id: ([A-Za-z0-9_-]+)/) || [])[1], mode = process.env.FAKE_CODEX;
writeFileSync(path.join(process.env.FAKE_CODEX_OUT, 'call.json'), JSON.stringify({ argv: process.argv.slice(2), cwd: process.cwd(), prompt: s }));
if (mode === 'login') { console.error('ERROR: Not logged in. Run codex login'); process.exit(1); }
if (mode === 'crash') { console.error('boom: model exploded'); process.exit(3); }
if (mode === 'story') { writeFileSync(path.join('episodes', id, 'story.json'), JSON.stringify({ scenes: [] })); process.exit(0); }
const { setStatus } = await import(pathToFileURL(path.join(process.cwd(), 'app', 'jobs.mjs')).href);
setStatus(id, 'storyboard', 'fake storyboard');
`);
  const bin = path.join(dir, process.platform === 'win32' ? 'fake-codex.cmd' : 'fake-codex');
  writeFileSync(bin, process.platform === 'win32' ? `@echo off\r\n"${process.execPath}" "%~dp0fake.mjs" %*\r\n` : `#!/bin/sh\nexec "${process.execPath}" "$(dirname "$0")/fake.mjs" "$@"\n`);
  if (process.platform !== 'win32') chmodSync(bin, 0o755);
  process.env.FAKE_CODEX_OUT = dir;
  return { bin, dir, call: () => JSON.parse(readFileSync(path.join(dir, 'call.json'), 'utf8')) };
}
const settle = async (running, id, ms = 20000) => { const t0 = Date.now(); while (running.has(id) && Date.now() - t0 < ms) await new Promise(r => setTimeout(r, 50)); await new Promise(r => setTimeout(r, 100)); };

test.after(() => {
  for (const id of made) { rmSync(path.join(EPISODES, id), { recursive: true, force: true }); for (const t of ['claude', 'codex']) rmSync(path.join(STUDIO, 'handoff', `${id}-${t}`), { recursive: true, force: true }); }
  const ho = path.join(STUDIO, 'handoff'); try { if (!readdirSync(ho).length) rmSync(ho, { recursive: true }); } catch {}
  for (const d of fakes) rmSync(d, { recursive: true, force: true });
  const tmp = path.join(STUDIO, 'tests', '.tmp'); try { if (!readdirSync(tmp).length) rmSync(tmp, { recursive: true }); } catch {}
});

test('buildPrompt: both targets carry the job id and the plan', () => {
  const id = fakeJob(), brief = JSON.parse(readFileSync(path.join(EPISODES, id, 'brief.json'), 'utf8'));
  const claude = buildPrompt('claude', { id, brief }), codex = buildPrompt('codex', { id, brief });
  for (const p of [claude, codex]) { assert.ok(p.includes(id)); assert.match(p, /approved .?plan/); assert.match(p, /scene by scene/); assert.match(p, /order of elements/); assert.match(p, /bridge\.mjs claim/); assert.match(p, /bridge\.mjs storyboard/); }
  assert.match(claude, /^Use the tvhead-video skill/);
  assert.doesNotMatch(codex, /Use the tvhead-video skill/);
  assert.match(codex, /AGENTS\.md/); assert.match(codex, /story-api\.md/); assert.match(codex, /Do NOT render/);
  assert.match(codex, /"look": "noir"/); assert.match(codex, /"format": "9:16"/); assert.match(codex, /"music": false/); assert.match(codex, /"arc": "heartbeat"/); assert.match(codex, /"voice": \{"ru":"voice123"\}/);
  assert.match(codex, /\{ "en": "\.\.\.", "ru": "\.\.\." \}/);
  assert.match(buildPrompt('codex', { id, brief, feedback: 'make scene 2 shorter' }), /make scene 2 shorter/);
  assert.match(buildPrompt('claude', { id, brief, feedback: 'make scene 2 shorter' }), /make scene 2 shorter/);
  assert.doesNotMatch(buildPrompt('claude', { id, brief: { ...brief, plan: undefined, references: undefined } }), /approved/);
  assert.throws(() => buildPrompt('gemini', { id, brief }), /target/);
  assert.throws(() => buildPrompt('codex', { id: '../x', brief }), /job id/);
});

test('buildPrompt: a motion look is honest about needing the motion-studio skill', () => {
  const id = fakeJob({ look: 'motion-reel', family: 'motion', languages: ['ru'] }), brief = JSON.parse(readFileSync(path.join(EPISODES, id, 'brief.json'), 'utf8'));
  const codex = buildPrompt('codex', { id, brief });
  assert.match(codex, /motion-studio/); assert.match(codex, /Claude Code/); assert.doesNotMatch(codex, /story-api\.md \(the whole/);
  assert.match(codex, /bridge\.mjs (fail|motion-ready)/);
  assert.match(buildPrompt('claude', { id, brief }), /motion-ready/);
  assert.ok(codexArgs(brief).includes('--add-dir'));
});

test('planMarkdown: a readable table, safe against pipes, and a fallback without a plan', () => {
  const md = planMarkdown(BRIEF, 'x');
  assert.match(md, /## Angle\n\nA battery is a hotel/); assert.match(md, /## Hook/); assert.match(md, /\| 1 \| hook \| 5 \| fast \| Your phone lies to you every morning\. \| a hotel sign/);
  assert.match(md, /closes a room \/ forever/); assert.match(md, /## Ending\n\n.*the last guest/); assert.match(md, /## Risks[^\n]*\n\n- do not quote/); assert.match(md, /https:\/\/example\.com\/ref1/);
  assert.match(planMarkdown({ topic: 't' }, 'x'), /no approved plan/);
  // the shape lib/ideation.js buildBrief() writes
  const real = planMarkdown({ topic: 't', duration: 30, plan: { version: 1, idea: 't', angle: { id: 'a1', title: 'Hotel of ions', pitch: 'Rooms close one by one', arc: 'heartbeat', arc_note: 'turn at the bricks' }, hook: { line: 'Your phone lies', visual: 'a sign flickers' },
    structure: [{ beat: 'hook', summary: 'the lie is shown', say_sample: 'It lies.', visual_metaphor: 'flickering sign', seconds: 5, pace: 'fast' }], rhythm: { total: 5, target: 30, scenes: [], note: 'fast 0-5s' },
    ending: 'Lights out.', endings: ['Lights out.', 'Check out early.'], visual_metaphors: ['a key rack'], risk_notes: ['verify: cycle count'], model: 'm', rounds: 2 } }, 'x');
  assert.match(real, /\*\*Hotel of ions\*\*/); assert.match(real, /Arc: heartbeat\. turn at the bricks/); assert.match(real, /Say \(first 3-5 s\): "Your phone lies"/); assert.match(real, /On screen: a sign flickers/);
  assert.match(real, /\| # \| beat \| what happens \| seconds \| pace \| say \(sample\) \| visual metaphor \|/); assert.match(real, /\| 1 \| hook \| the lie is shown \| 5 \| fast \| It lies\. \| flickering sign \|/);
  assert.match(real, /fast 0-5s \(plan 5 s, target 30 s\)/); assert.match(real, /chose: "Lights out\."/); assert.match(real, /not chosen\)\n\n- Check out early\./); assert.match(real, /- verify: cycle count/); assert.match(real, /- a key rack/);
  assert.doesNotMatch(real, /## (model|rounds|version|idea)/); assert.doesNotMatch(real, /\[object/);
});

test('exportPackage: writes every file for both targets and returns the prompt', () => {
  const id = fakeJob();
  for (const target of ['codex', 'claude']) {
    const r = exportPackage({ id, target });
    assert.equal(r.dir, path.join(STUDIO, 'handoff', `${id}-${target}`));
    for (const f of ['brief.json', 'plan.md', 'instructions.md', 'prompt.txt', 'context.md', ...DOCS.map(d => `docs/${d}`)]) { assert.ok(r.files.includes(f), f); assert.ok(existsSync(path.join(r.dir, f)), f); }
    assert.equal(existsSync(path.join(r.dir, 'AGENTS.md')), target === 'codex');
    assert.ok(r.prompt.includes(id)); assert.equal(readFileSync(path.join(r.dir, 'prompt.txt'), 'utf8').trim(), r.prompt.trim());
    assert.deepEqual(JSON.parse(readFileSync(path.join(r.dir, 'brief.json'), 'utf8')).plan, BRIEF.plan);
    const ins = readFileSync(path.join(r.dir, 'instructions.md'), 'utf8'), ctx = readFileSync(path.join(r.dir, 'context.md'), 'utf8');
    assert.doesNotMatch(ins, /\{\{\w+\}\}/); assert.ok(ins.includes(`node app/bridge.mjs storyboard ${id}`)); assert.match(ins, /Definition of done/); assert.match(ins, /Do not render the final video/);
    assert.ok(ctx.includes(path.join(r.dir, 'docs', 'story-api.md'))); assert.ok(ctx.includes(path.join(STUDIO, 'episodes', 'look-noir', 'story.json'))); assert.match(ctx, /https:\/\/example\.com\/ref1/);
    assert.ok(r.prompt.includes(path.join(r.dir, target === 'codex' ? 'docs' : 'plan.md')));
  }
  assert.throws(() => exportPackage({ id: '_no-such-job', target: 'codex' }), /No brief/);
});

test('templates: the studio AGENTS.md and the skill copies match lib/handoff-templates', () => {
  const tpl = path.join(STUDIO, 'lib', 'handoff-templates'), skill = path.resolve(STUDIO, '..', '..', 'handoff', 'templates');
  assert.equal(readFileSync(path.join(STUDIO, 'AGENTS.md'), 'utf8'), readFileSync(path.join(tpl, 'AGENTS.md'), 'utf8'));
  if (existsSync(skill)) for (const f of readdirSync(tpl)) assert.equal(readFileSync(path.join(skill, f), 'utf8'), readFileSync(path.join(tpl, f), 'utf8'), f);
});

test('startCodexCli: a failing CLI marks the job as error and keeps the brief', async () => {
  const fake = fakeCodex(), running = new Map();
  let id = fakeJob(); process.env.FAKE_CODEX = 'login';
  assert.equal(startCodexCli(id, undefined, { running, bin: fake.bin }), true);
  assert.equal(getJob(id).status, 'storyboarding'); assert.ok(running.has(id));
  await settle(running, id);
  let j = getJob(id);
  assert.equal(j.status, 'error'); assert.match(j.error, /codex login/); assert.ok(existsSync(path.join(EPISODES, id, 'brief.json')));
  assert.match(readFileSync(path.join(EPISODES, id, 'codex.log'), 'utf8'), /Not logged in/);
  const call = fake.call();
  assert.equal(call.argv[0], 'exec'); assert.equal(call.argv.at(-1), '-'); assert.ok(call.argv.includes('workspace-write')); assert.equal(path.resolve(call.cwd), path.resolve(STUDIO)); assert.ok(call.prompt.includes(`Job id: ${id}`));
  assert.ok(existsSync(path.join(STUDIO, 'handoff', `${id}-codex`, 'instructions.md')));

  id = fakeJob({ uiLang: 'ru' }); process.env.FAKE_CODEX = 'crash';
  startCodexCli(id, undefined, { running, bin: fake.bin }); await settle(running, id);
  j = getJob(id);
  assert.equal(j.status, 'error'); assert.match(j.error, /кодом 3/); assert.match(j.error, /boom: model exploded/); assert.match(j.error, /codex\.log/);

  id = fakeJob();
  assert.equal(startCodexCli(id, undefined, { running, bin: path.join(fake.dir, 'missing-codex.cmd') }), false);
  assert.equal(getJob(id).status, 'error'); assert.match(getJob(id).error, /not installed/);
});

test('startCodexCli: a CLI that hands in the storyboard is left alone; a story without stills goes to the app', async () => {
  const fake = fakeCodex(), running = new Map();
  let id = fakeJob(); process.env.FAKE_CODEX = 'ok';
  assert.equal(startCodexCli(id, undefined, { running, bin: fake.bin }), true);
  assert.equal(startCodexCli(id, undefined, { running, bin: fake.bin }), false);   // already running
  await settle(running, id);
  let j = getJob(id);
  assert.equal(j.status, 'storyboard'); assert.ok(!j.error); assert.equal(j.history.at(-1).msg, 'fake storyboard');

  id = fakeJob(); process.env.FAKE_CODEX = 'story';
  const asked = [];
  startCodexCli(id, 'shorter please', { running, bin: fake.bin, storyboard: jid => asked.push(jid) }); await settle(running, id);
  assert.deepEqual(asked, [id]); assert.equal(getJob(id).status, 'storyboarding'); assert.match(fake.call().prompt, /shorter please/);
});
