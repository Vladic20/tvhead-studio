// lib/ideation.js without the network: JSON repair, shape normalisation, the free-model fallback chain, the cache, the brief and the plan store.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, rmSync, existsSync, readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import * as I from '../lib/ideation.js';

const HERE = path.dirname(fileURLToPath(import.meta.url)), TMP = path.join(HERE, '.tmp', `ideation-${process.pid}`);
mkdirSync(TMP, { recursive: true });
test.after(() => rmSync(TMP, { recursive: true, force: true }));
let n = 0; const dir = () => path.join(TMP, `c${n++}`);

const scene = (beat, seconds, pace = 'steady') => ({ beat, summary: `what happens in ${beat}`, say_sample: `Line for ${beat}.`, visual_metaphor: `a battery drains during ${beat}`, seconds, pace });
const angle = (id, title) => ({ id, title, pitch: 'Why it works.', hook: { line: 'You are not lazy.', visual: 'a figure melts into a sofa' }, arc: 'heartbeat', arc_note: 'belief breaks at 20s',
  structure: [scene('hook', 5, 'fast'), scene('setup', 15), scene('turn', 10, 'pause'), scene('proof', 20), scene('payoff', 10)], endings: ['Echo.', 'Question?'], look_suggestion: { id: 'doodle', why: 'calm' }, score: { hook: 5, clarity: 4, visual: 4, novelty: 3 } });
const PLAN = { angles: [angle('a1', 'Personal story'), angle('a2', 'Myth busting'), angle('a3', 'What if')], recommended: { id: 'a2', why: 'sharpest hook' }, visual_metaphors: ['a clock melting'], hook_options: ['Sleep is not rest.'], risk_notes: ['verify: 96 times a day'] };
const INPUT = { idea: 'Почему мы устаём, даже когда высыпаемся', format: '9:16', duration: 60, languages: ['ru'], look: 'auto', notes: '', looks: [{ id: 'doodle', label: 'Doodle' }, { id: 'noir', label: 'Noir' }, { id: 'motion-reel', label: 'Reel', family: 'motion' }] };
const reply = (content, model = 'x/y:free') => ({ ok: true, status: 200, text: async () => JSON.stringify({ model, choices: [{ message: { content } }] }) });
const http = status => ({ ok: false, status, text: async () => '{"error":{"message":"nope"}}' });
// a fake OpenRouter: script[model] is a list of answers taken in order (the last one repeats)
function fake(script) {
  const calls = [];
  const fetch = async (url, o) => {
    const b = JSON.parse(o.body); calls.push({ url, model: b.model, json: !!b.response_format, think: b.reasoning, auth: o.headers.Authorization });
    const q = script[b.model] || [http(404)], r = q.length > 1 ? q.shift() : q[0];
    if (r instanceof Error) throw r;
    return typeof r === 'function' ? r(o) : r;
  };
  return { fetch, calls };
}
const opts = (f, extra = {}) => ({ fetch: f.fetch, apiKey: 'test-key', cacheDir: dir(), lang: 'ru', ...extra });

test('extractJson: fences, prose around, trailing commas, raw line breaks, think blocks', () => {
  assert.deepEqual(I.extractJson('Sure!\n```json\n{"a": [1, 2,], "b": {"c": "x",},}\n```\nHope it helps'), { a: [1, 2], b: { c: 'x' } });
  assert.deepEqual(I.extractJson('<think>{"not": "this"}</think> here: {"text": "line one\nline two, } still text"} and more }'), { text: 'line one\nline two, } still text' });
  assert.deepEqual(I.extractJson('\uFEFF{"a":{"b":[{"c":1}]}} trailing {"x":2}'), { a: { b: [{ c: 1 }] } });
});
test('extractJson: an answer cut off by the token limit keeps its complete part', () => {
  const j = I.extractJson('{"angles":[{"title":"A","structure":[{"summary":"s"}]},{"title":"B","structure":[{"summary":"half of a sen');
  assert.equal(j.angles[0].title, 'A');
  const k = I.extractJson('{"angles":[{"title":"A"},{"title":"B", "pitch": ');
  assert.equal(k.angles[0].title, 'A');
});
test('extractJson: no object → bad_json', () => {
  for (const s of ['', 'I cannot help with that', '[1,2,3]', null]) assert.throws(() => I.extractJson(s), { code: 'bad_json' });
});

test('normalizePlan survives garbage', () => {
  for (const junk of [null, 42, 'text', [], { angles: 'no' }, { angles: [null, 7, 'x', {}, { title: 'only a title' }] }]) {
    const p = I.normalizePlan(junk, INPUT);
    assert.deepEqual(p.angles, []); assert.equal(p.recommended, null); assert.deepEqual(p.risk_notes, []);
  }
});
test('normalizePlan clamps, fills and drops', () => {
  const big = 'я'.repeat(5000);
  const p = I.normalizePlan({ angles: [
    { id: 'A 1!', title: big, pitch: big, hook: 'just a string', arc: 'weird', structure: [{ beat: 'HOOK', summary: big, seconds: '7', pace: 'FAST' }, { say: 'short key', seconds: -5 }, { visual: 'pic', pace: 9 }, {}, 'junk', ...Array(12).fill({ summary: 'more', seconds: 1 })],
      endings: ['a', 'a', 'b', 'c', 'd'], look_suggestion: { id: 'nope' }, score: { hook: 99, clarity: 'x', visual: 0 } },
    { id: 'A 1!', title: 'dup id', structure: [{ summary: 1 }, { summary: 2 }, { summary: 3 }], look_suggestion: 'noir' },
    ...Array(6).fill(0).map((_, i) => angle(`z${i}`, `T${i}`)),
  ], recommended: { id: 'missing' }, hook_options: [1, { line: 'obj' }, null, '', ...Array(9).fill('x')], visual_metaphors: 'one string', risk_notes: { a: 1 } }, INPUT);
  assert.equal(p.angles.length, 5);
  const a = p.angles[0];
  assert.equal(a.id, 'a-1'); assert.equal(a.title.length, 120); assert.equal(a.hook.line, 'just a string'); assert.equal(a.arc, 'custom');
  assert.equal(a.structure.length, 9); assert.equal(a.structure[0].beat, 'hook'); assert.equal(a.structure[0].pace, 'fast'); assert.equal(a.structure[0].summary.length, 300);
  assert.ok(a.structure.every(s => s.seconds >= 1 && PACES.includes(s.pace)));
  assert.deepEqual(a.endings, ['a', 'b', 'c']); assert.equal(a.look_suggestion, null);
  assert.deepEqual(a.score, { hook: 5, clarity: 3, visual: 1, novelty: 3 });
  assert.notEqual(p.angles[1].id, a.id); assert.equal(p.angles[1].look_suggestion.id, 'noir');
  assert.ok(p.angles.some(x => x.id === p.recommended.id));
  assert.deepEqual(p.hook_options, ['1', 'obj', 'x']); assert.deepEqual(p.visual_metaphors, ['one string']); assert.deepEqual(p.risk_notes, []);
});
const PACES = I.PACES;
test('scene seconds are rescaled to the target length', () => {
  const a = I.normalizeAngle({ title: 't', structure: [scene('hook', 50), scene('turn', 100), scene('payoff', 50)] }, 0, { duration: 60 });
  assert.equal(a.structure.reduce((s, x) => s + x.seconds, 0), 60);
  const loose = I.normalizeAngle({ title: 't', structure: [scene('hook', 50), { beat: 'x' }] }, 0, { duration: 60 }, { loose: true });
  assert.equal(loose.structure.length, 2); assert.equal(loose.structure[0].seconds, 50);
});

test('only free models are ever called', async () => {
  assert.ok(I.isFreeModel('openrouter/free')); assert.ok(I.isFreeModel('google/gemma-4-31b-it:free'));
  for (const id of ['openai/gpt-4o', 'anthropic/claude-sonnet-4', 'openrouter/auto', 'x/y:free:extended', ':free', '', null]) { assert.equal(I.isFreeModel(id), false); assert.throws(() => I.assertFree(id), { code: 'paid_model' }); }
  assert.deepEqual(I.priorityModels({ TVHEAD_IDEATION_MODELS: 'openai/gpt-4o, a/b:free ,openrouter/free' }), ['a/b:free', 'openrouter/free']);
  assert.deepEqual(I.priorityModels({ TVHEAD_IDEATION_MODELS: 'openai/gpt-4o' }), I.DEFAULT_MODELS);
  assert.ok(I.DEFAULT_MODELS.every(I.isFreeModel));
  const f = fake({ 'openai/gpt-4o': [reply(JSON.stringify(PLAN))] });
  await assert.rejects(I.ideate(INPUT, opts(f, { models: ['openai/gpt-4o'] })), { code: 'no_models' });
  assert.equal(f.calls.length, 0);
});
test('discovery keeps free text models with a 16k context and caches them', async () => {
  const free = { prompt: '0', completion: '0' }, text = { output_modalities: ['text'] };
  const data = [{ id: 'big/free-one:free', context_length: 131072, pricing: free, architecture: text }, { id: 'small/ctx:free', context_length: 8192, pricing: free, architecture: text },
    { id: 'paid/model', context_length: 200000, pricing: { prompt: '0.000003', completion: '0.00001' }, architecture: text }, { id: 'zero/priced', context_length: 200000, pricing: free, architecture: text },
    { id: 'liar/priced:free', context_length: 200000, pricing: { prompt: '0.1', completion: '0' }, architecture: text }, { id: 'tts/voice:free', context_length: 32000, pricing: free, architecture: { output_modalities: ['audio'] } },
    { id: 'mid/free-two:free', context_length: 32768, pricing: free, architecture: { modality: 'text+image->text' } }];
  let hits = 0; const cacheDir = dir(), fetch = async () => { hits++; return { ok: true, status: 200, json: async () => ({ data }) }; };
  const offline = async () => { throw new Error('offline'); };
  assert.deepEqual(await I.discoverModels({ fetch, cacheDir }), ['big/free-one:free', 'mid/free-two:free']);
  assert.deepEqual(await I.discoverModels({ fetch: offline, cacheDir }), ['big/free-one:free', 'mid/free-two:free']);
  assert.equal(hits, 1);
  assert.deepEqual(await I.discoverModels({ fetch: offline, cacheDir: dir() }), []);
});

test('fallback: 429 → the next model answers', async () => {
  I.resetFailures();
  const f = fake({ 'a/one:free': [http(429)], 'b/two:free': [reply('```json\n' + JSON.stringify(PLAN) + '\n```', 'b/two-real:free')] });
  const seen = [], r = await I.ideate(INPUT, opts(f, { models: ['a/one:free', 'b/two:free'], onAttempt: a => seen.push(a.model) }));
  assert.equal(r.model, 'b/two:free'); assert.equal(r.served, 'b/two-real:free'); assert.equal(r.attempts, 2); assert.equal(r.cached, false);
  assert.deepEqual(r.tried, [{ model: 'a/one:free', error: 'http_429', detail: '{"error":{"message":"nope"}}' }]);
  assert.deepEqual(seen, ['a/one:free', 'b/two:free']);
  assert.equal(r.angles.length, 3); assert.equal(r.recommended.id, 'a2');
  assert.ok(f.calls.every(c => c.auth === 'Bearer test-key' && c.url.endsWith('/chat/completions') && c.json));
  // the model that failed is remembered: it goes to the end of the chain
  assert.deepEqual(await I.modelChain({ models: ['a/one:free', 'b/two:free'] }), ['b/two:free', 'a/one:free']);
  I.resetFailures();
});
test('fallback: broken JSON, an empty answer, a useless shape, 402, 503 and a thrown network error', async () => {
  I.resetFailures();
  const f = fake({ 'a/1:free': [reply('I think the best angle is… {"angles": oops')], 'a/2:free': [reply('   ')], 'a/3:free': [reply(JSON.stringify({ angles: [{ title: 'lonely' }] }))],
    'a/4:free': [http(402)], 'a/5:free': [http(503)], 'a/6:free': [new Error('socket hang up')], 'a/7:free': [reply(JSON.stringify(PLAN))] });
  const models = [1, 2, 3, 4, 5, 6, 7].map(i => `a/${i}:free`);
  const r = await I.ideate(INPUT, opts(f, { models, maxAttempts: 7 }));
  assert.equal(r.model, 'a/7:free'); assert.equal(r.attempts, 7);
  assert.deepEqual(r.tried.map(x => x.error), ['bad_json', 'empty', 'bad_shape', 'http_402', 'http_503', 'network']);
  I.resetFailures();
});
test('fallback: HTTP 400 retries the same model with a plainer request; all failing → all_failed', async () => {
  I.resetFailures();
  const f = fake({ 'a/1:free': [http(400), reply(JSON.stringify(PLAN))] });
  const r = await I.ideate(INPUT, opts(f, { models: ['a/1:free'] }));
  assert.equal(r.model, 'a/1:free'); assert.deepEqual(f.calls.map(c => c.json), [true, false]); assert.deepEqual(f.calls.map(c => c.think), [{ enabled: false }, { enabled: false }]);
  const h = fake({ 'a/9:free': [http(400), http(400), reply(JSON.stringify(PLAN))] });
  assert.equal((await I.ideate(INPUT, opts(h, { models: ['a/9:free'] }))).attempts, 3); assert.deepEqual(h.calls.map(c => [c.json, !!c.think]), [[true, true], [false, true], [false, false]]);
  const g = fake({ 'a/2:free': [http(429)], 'a/3:free': [http(500)] });
  await assert.rejects(I.ideate(INPUT, opts(g, { models: ['a/2:free', 'a/3:free'] })), e => e.code === 'all_failed' && e.tried.length === 2);
  I.resetFailures();
});
test('timeout moves on, a rejected key and a cancel stop the chain', async () => {
  I.resetFailures();
  const hang = o => new Promise((_, rej) => o.signal.addEventListener('abort', () => rej(new Error('aborted'))));
  const f = fake({ 'a/1:free': [hang], 'a/2:free': [reply(JSON.stringify(PLAN))] });
  const r = await I.ideate(INPUT, opts(f, { models: ['a/1:free', 'a/2:free'], timeoutMs: 30 }));
  assert.equal(r.model, 'a/2:free'); assert.equal(r.tried[0].error, 'timeout');
  const g = fake({ 'a/3:free': [http(401)], 'a/4:free': [reply(JSON.stringify(PLAN))] });
  await assert.rejects(I.ideate(INPUT, opts(g, { models: ['a/3:free', 'a/4:free'] })), { code: 'bad_key' });
  assert.equal(g.calls.length, 1);
  const ctrl = new AbortController(), k = fake({ 'a/5:free': [hang], 'a/6:free': [reply(JSON.stringify(PLAN))] });
  setTimeout(() => ctrl.abort(), 20);
  await assert.rejects(I.ideate(INPUT, opts(k, { models: ['a/5:free', 'a/6:free'], signal: ctrl.signal })), { code: 'cancelled' });
  assert.equal(k.calls.length, 1);
  I.resetFailures();
});
test('no key → no_key, and nothing is fetched', async () => {
  const f = fake({}), saved = process.env.OPENROUTER_API_KEY; delete process.env.OPENROUTER_API_KEY;
  try { await assert.rejects(I.ideate(INPUT, { fetch: f.fetch, cacheDir: dir(), models: ['a/1:free'] }), { code: 'no_key' }); }
  finally { if (saved !== undefined) process.env.OPENROUTER_API_KEY = saved; }
  assert.equal(f.calls.length, 0);
  await assert.rejects(I.ideate({ idea: '  ' }, opts(f)), { code: 'no_idea' });
});

test('cache: hit, miss on another input or seed, fresh bypasses and rewrites', async () => {
  I.resetFailures();
  const second = { ...PLAN, angles: [angle('b1', 'Other one'), angle('b2', 'Other two')], recommended: { id: 'b1' } };
  const f = fake({ 'a/1:free': [reply(JSON.stringify(PLAN)), reply(JSON.stringify(second))] }), o = opts(f, { models: ['a/1:free'] });
  const r1 = await I.ideate(INPUT, o), r2 = await I.ideate({ ...INPUT, voices: { ru: 'some-voice' } }, o);   // job-only settings do not change the plan
  assert.equal(f.calls.length, 1); assert.equal(r2.cached, true); assert.equal(r2.attempts, 0); assert.equal(r2.model, 'a/1:free'); assert.deepEqual(r2.angles, r1.angles);
  assert.equal(readdirSync(path.join(o.cacheDir, 'ideation')).length, 1);
  const r3 = await I.ideate(INPUT, { ...o, fresh: true });
  assert.equal(f.calls.length, 2); assert.equal(r3.cached, false); assert.equal(r3.angles[0].title, 'Other one');
  assert.equal((await I.ideate(INPUT, o)).angles[0].title, 'Other one');   // fresh rewrote the entry
  await I.ideate(INPUT, { ...o, seed: 1, avoid: ['Personal story'] }); assert.equal(f.calls.length, 3);   // another round is another key
  await I.ideate({ ...INPUT, duration: 30 }, o); assert.equal(f.calls.length, 4);
  await I.ideate(INPUT, { ...o, lang: 'en' }); assert.equal(f.calls.length, 5);
  assert.notEqual(I.cacheKey('ideate', { a: 1 }), I.cacheKey('refine', { a: 1 }));
});

test('the prompt carries the craft rules, the brief and the languages', async () => {
  I.resetFailures();
  let sent; const fetch = async (u, o) => { sent = JSON.parse(o.body); return reply(JSON.stringify(PLAN)); };
  await I.ideate({ ...INPUT, notes: 'без морали в конце', references: [{ title: 'Kinetic reel', prompt: 'x'.repeat(3000), keep: 'ритм и движение камеры', tags: ['type'] }], pack: { title: 'Мой стиль', notes: 'говорим на ты' } },
    { fetch, apiKey: 'k', cacheDir: dir(), models: ['a/1:free'], lang: 'ru', seed: 1, avoid: ['Personal story'] });
  const [sys, user] = sent.messages.map(m => m.content);
  assert.equal(sent.model, 'a/1:free'); assert.deepEqual(sent.response_format, { type: 'json_object' });
  for (const s of ['first 3-5 seconds', 'tension -> turn -> payoff', 'VISUAL METAPHOR', 'RHYTHM', 'ENDINGS', 'Never invent statistics', 'SELF-CHECK', 'boring', 'differ in APPROACH', 'in Russian']) assert.ok(sys.includes(s), s);
  for (const s of ['Почему мы устаём', '9:16 vertical', '60 s', 'без морали в конце', 'keep: ритм и движение камеры', 'Мой стиль', 'говорим на ты', 'doodle: Doodle', '"Personal story"']) assert.ok(user.includes(s), s);
  assert.ok(!/\{\{\w+\}\}/.test(sys + user), 'no unfilled placeholder'); assert.ok(user.length < 4000);
});

test('refine: applies notes to one angle, keeps its id, is cached per notes', async () => {
  I.resetFailures();
  const better = { angle: { ...angle('zzz', 'Myth busting, sharper'), hook: { line: 'Сон не лечит усталость.', visual: '' } }, changes: ['hook shortened', 'scene 3 merged'], risk_notes: ['verify: the number'] };
  let sent; const f = fake({ 'a/1:free': [o => { sent = JSON.parse(o.body); return reply(JSON.stringify(better)); }] }), o = opts(f, { models: ['a/1:free'], input: INPUT });
  const r = await I.refine(PLAN, { angleId: 'a2', notes: 'короче хук', edits: { title: 'My edited title' } }, o);
  assert.equal(r.angle.id, 'a2'); assert.equal(r.angle.title, 'Myth busting, sharper'); assert.equal(r.angle.hook.line, 'Сон не лечит усталость.'); assert.equal(r.angle.hook.visual, 'a figure melts into a sofa');
  assert.deepEqual(r.changes, ['hook shortened', 'scene 3 merged']); assert.equal(r.model, 'a/1:free');
  assert.ok(sent.messages[1].content.includes('My edited title') && sent.messages[1].content.includes('короче хук') && sent.messages[0].content.includes('boring-scene check'));
  await I.refine(PLAN, { angleId: 'a2', notes: 'короче хук', edits: { title: 'My edited title' } }, o); assert.equal(f.calls.length, 1);
  await I.refine(PLAN, { angleId: 'a2', notes: 'другая заметка' }, o); assert.equal(f.calls.length, 2);
  await assert.rejects(I.refine(PLAN, { angleId: 'nope' }, o), { code: 'no_angle' });
});

test('buildBrief: the fields POST /api/jobs accepts', () => {
  const input = { ...INPUT, notes: 'тон спокойный', references: [{ id: 'r1', title: 'Ref', author: 'me', url: 'https://x', poster: '', tags: ['a'], prompt: 'p', keep: 'ритм' }], pack: { id: 'pk', title: 'Pack', notes: 'rules' },
    voices: { ru: 'v1' }, music: 'lofi', captions: true, library: ['card-1', '../bad'], castIdeas: 'кот', uiLang: 'ru' };
  const b = I.buildBrief(input, PLAN.angles[1], { risk_notes: ['verify: x'], visual_metaphors: ['m'], model: 'a/1:free', rounds: 2, ending: 1, engine: 'session', autoRender: false });
  assert.equal(b.topic, INPUT.idea); assert.deepEqual(b.languages, ['ru']); assert.equal(b.format, '9:16'); assert.equal(b.duration, 60);
  assert.equal(b.look, 'doodle'); assert.equal(b.arc, 'heartbeat'); assert.equal(b.engine, 'session'); assert.equal(b.autoRender, false); assert.equal(b.uiLang, 'ru');
  assert.ok(b.notes.startsWith('тон спокойный') && b.notes.includes('APPROVED PLAN') && b.notes.includes('Myth busting') && b.notes.includes('You are not lazy.') && b.notes.includes('[turn, 10s, pause]') && b.notes.length <= 4000);
  assert.equal(b.plan.version, 1); assert.equal(b.plan.idea, INPUT.idea); assert.equal(b.plan.angle.title, 'Myth busting'); assert.equal(b.plan.hook.line, 'You are not lazy.');
  assert.equal(b.plan.structure.length, 5); assert.equal(b.plan.ending, 'Question?'); assert.equal(b.plan.rhythm.total, 60); assert.equal(b.plan.rhythm.scenes[2].start, 20); assert.ok(b.plan.rhythm.note.includes('pause 20-30s'));
  assert.deepEqual(b.plan.risk_notes, ['verify: x']); assert.deepEqual(b.plan.visual_metaphors, ['m']); assert.equal(b.plan.model, 'a/1:free'); assert.equal(b.plan.rounds, 2);
  assert.deepEqual(b.references, [{ id: 'r1', title: 'Ref', author: 'me', url: 'https://x', poster: '', tags: ['a'], prompt: 'p', keep: 'ритм' }]); assert.deepEqual(b.pack, { id: 'pk', title: 'Pack' });
  assert.deepEqual(b.voices, { ru: 'v1' }); assert.equal(b.music, 'lofi'); assert.equal(b.captions, true); assert.deepEqual(b.library, ['card-1']); assert.equal(b.castIdeas, 'кот');
  assert.ok(JSON.stringify(b.plan).length < 80000);
  const known = ['topic', 'languages', 'format', 'duration', 'theme', 'look', 'music', 'arc', 'voices', 'notes', 'captions', 'autoRender', 'engine', 'refs', 'castIdeas', 'worldIdeas', 'invent', 'library', 'uiLang', 'plan', 'planId', 'references', 'pack'];
  assert.deepEqual(Object.keys(b).filter(k => !known.includes(k)), []);
});
test('buildBrief: the look choice, a motion look, overrides and a hand-written angle', () => {
  assert.equal(I.buildBrief({ ...INPUT, look: 'noir' }, PLAN.angles[0]).look, 'noir');
  assert.equal(I.buildBrief(INPUT, { ...PLAN.angles[0], look_suggestion: { id: 'noir' } }).look, 'noir');
  const m = I.buildBrief({ ...INPUT, format: '16:9', languages: ['ru', 'en'], look: 'motion-reel' }, PLAN.angles[0]);
  assert.equal(m.format, '9:16'); assert.deepEqual(m.languages, ['ru']);
  const o = I.buildBrief(INPUT, PLAN.angles[0], { overrides: { duration: 30, format: '16:9', look: 'noir' }, hookLine: 'Other hook', arc: 'payoff' });
  assert.equal(o.duration, 30); assert.equal(o.format, '16:9'); assert.equal(o.look, 'noir'); assert.equal(o.plan.hook.line, 'Other hook'); assert.equal(o.arc, 'payoff');
  const manual = I.emptyAngle(INPUT); manual.title = 'Мой угол'; manual.structure[0].summary = 'Сцена';
  const b = I.buildBrief(INPUT, manual);
  assert.equal(b.plan.structure.length, 1); assert.equal(b.arc, 'auto'); assert.equal(b.look, 'doodle'); assert.equal(b.pack, undefined); assert.equal(b.plan.ending, '');
  assert.equal(I.buildBrief({ idea: 'x' }, null).topic, 'x');
});

test('plan store and the shared steps: ideate → choose → refine → brief', async () => {
  I.resetFailures();
  const studio = dir(), better = { angle: angle('a2', 'Sharper'), changes: ['c'], risk_notes: ['still weak: scene 4'] };
  const f = fake({ 'a/1:free': [reply(JSON.stringify(PLAN)), reply(JSON.stringify(better))] }), o = opts(f, { models: ['a/1:free'] });
  const plan = I.createPlan({ ...INPUT, uiLang: 'ru' }, studio);
  assert.match(plan.id, I.ID_RE); assert.equal(plan.status, 'angles'); assert.ok(existsSync(path.join(studio, 'plans', plan.id, 'plan.json')));
  await I.runIdeate(plan, o); assert.equal(plan.rounds[0].kind, 'ideate'); assert.equal(plan.rounds[0].model, 'a/1:free'); assert.equal(plan.rounds[0].result.angles.length, 3);
  assert.throws(() => I.chooseAngle(plan, 'nope'), { code: 'no_angle' });
  I.chooseAngle(plan, 'a2'); assert.equal(plan.chosen, 'a2'); assert.equal(plan.angle.title, 'Myth busting');
  await I.runRefine(plan, 'sharper', o); assert.equal(plan.rounds[1].kind, 'refine'); assert.equal(plan.angle.title, 'Sharper'); assert.deepEqual(plan.rounds[1].result.changes, ['c']);
  I.planBrief(plan); assert.equal(plan.brief.plan.angle.title, 'Sharper'); assert.equal(plan.brief.plan.rounds, 2); assert.deepEqual(plan.brief.plan.risk_notes, ['still weak: scene 4', 'verify: 96 times a day']);
  I.savePlan(plan, studio);
  assert.equal(I.readPlan(plan.id, studio).brief.topic, INPUT.idea); assert.equal(I.listPlans(studio).length, 1);
  assert.equal(I.readPlan('../x', studio), null); assert.equal(I.deletePlan('..', studio), false);
  assert.equal(I.deletePlan(plan.id, studio), true); assert.equal(I.listPlans(studio).length, 0);
});

test('the skill prompt copies match the canonical prompts', { skip: !existsSync(path.join(HERE, '..', '..', '..', 'ideation', 'prompts')) && 'the ideation skill is not next to this studio' }, () => {
  for (const kind of ['ideate', 'refine']) assert.equal(readFileSync(path.join(HERE, '..', '..', '..', 'ideation', 'prompts', `${kind}.md`), 'utf8').replace(/\r\n/g, '\n'), I.promptDoc(kind));
});
