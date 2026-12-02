// Planning before any story.json exists: raw idea → 3–5 different angles → refine rounds → a brief for POST /api/jobs.
// Only FREE OpenRouter models are ever called (openrouter/free or ids ending in ":free"), with a fallback chain and a disk cache.
//   ideate(input, opts) · refine(plan, { angleId, notes, edits }, opts) · buildBrief(input, angle, extras)  (no LLM)
//   opts: { lang: 'ru'|'en', fetch, apiKey, models, fresh, seed, avoid, count, cacheDir, timeoutMs, signal, onAttempt({ model, attempt }) }
// Plans live in <studio>/plans/<id>/plan.json; the app (app/plan-api.mjs) and the ideation skill CLI share the store below.
// The prompt text here is canonical; plugins/tvhead/skills/ideation/prompts/*.md are generated copies (ideate.mjs prompts --write).
import { createHash, randomBytes } from 'node:crypto';
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, renameSync, rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const PROMPT_VERSION = 1;
export const DEFAULT_MODELS = ['openrouter/free', 'nvidia/nemotron-3-ultra-550b-a55b:free', 'google/gemma-4-31b-it:free'];
export const ARCS = ['heartbeat', 'payoff', 'custom'], PACES = ['fast', 'steady', 'pause'];
const API = 'https://openrouter.ai/api/v1', DAY = 86400000, COOLDOWN = 600000;

const fail = (message, code, extra) => Object.assign(new Error(message), { code, ideation: true }, extra);
const readJson = (file, def = null) => { try { return JSON.parse(readFileSync(file, 'utf8')); } catch { return def; } };
const writeJson = (file, obj) => { mkdirSync(path.dirname(file), { recursive: true }); const tmp = `${file}.${process.pid}.tmp`; writeFileSync(tmp, JSON.stringify(obj, null, 2)); renameSync(tmp, file); };
const cacheRoot = o => o?.cacheDir || path.join(STUDIO, 'cache');

// ─── free models ──────────────────────────────────────────────────────────────────────────────
export const isFreeModel = id => typeof id === 'string' && (id === 'openrouter/free' || /^[\w.-]+\/[\w.:-]+:free$/.test(id));
export function assertFree(id) { if (!isFreeModel(id)) throw fail(`"${id}" is not a free model: planning only calls openrouter/free or ids ending in ":free"`, 'paid_model'); return id; }
export function priorityModels(env = process.env) {
  const own = String(env.TVHEAD_IDEATION_MODELS || '').split(',').map(s => s.trim()).filter(isFreeModel);
  return own.length ? own : [...DEFAULT_MODELS];
}
const zero = v => v == null || +v === 0;
export function pickFreeModels(list) {   // from GET /models: free, text out, context ≥ 16k; the largest context first
  return (Array.isArray(list) ? list : []).filter(m => m && isFreeModel(m.id) && m.id !== 'openrouter/free' && zero(m.pricing?.prompt) && zero(m.pricing?.completion)
    && (m.context_length || m.top_provider?.context_length || 0) >= 16000
    && (Array.isArray(m.architecture?.output_modalities) ? m.architecture.output_modalities.includes('text') && m.architecture.output_modalities.length === 1 : /->text$/.test(m.architecture?.modality || '->text')))
    .sort((a, b) => (b.context_length || 0) - (a.context_length || 0)).map(m => m.id);
}
export async function discoverModels(opts = {}) {
  const file = path.join(cacheRoot(opts), 'ideation-models.json'), now = Date.now(), saved = readJson(file);
  if (!opts.refresh && saved && now - saved.at < DAY && Array.isArray(saved.models)) return saved.models.filter(isFreeModel);
  try {
    const res = await (opts.fetch || globalThis.fetch)(`${API}/models`, { signal: AbortSignal.timeout(15000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const models = pickFreeModels((await res.json()).data);
    if (models.length) writeJson(file, { at: now, models });
    return models.length ? models : (saved?.models || []).filter(isFreeModel);
  } catch { return (saved?.models || []).filter(isFreeModel); }
}
export const knownModels = (opts = {}) => [...new Set([...priorityModels(opts.env), ...((readJson(path.join(cacheRoot(opts), 'ideation-models.json'))?.models) || []).filter(isFreeModel)])];

const failed = new Map();   // model id → time until which it is skipped (in memory)
export const lastAnswer = { model: null, served: null, at: null };
export function resetFailures() { failed.clear(); }
export async function modelChain(opts = {}) {
  const good = opts.models ? null : readJson(path.join(cacheRoot(opts), 'ideation-last.json'));   // the model that answered quickly last time goes first for a day
  const base = opts.models ? opts.models.filter(isFreeModel) : [...new Set([...(good && Date.now() - good.at < DAY && isFreeModel(good.model) ? [good.model] : []), ...priorityModels(opts.env), ...(opts.discover === false ? [] : await discoverModels(opts))])];
  const now = Date.now(), ok = base.filter(m => !(failed.get(m) > now)), cold = base.filter(m => failed.get(m) > now);
  return [...ok, ...cold].slice(0, opts.maxAttempts || 6);   // recently failed models go last instead of being lost
}

// ─── JSON out of whatever the model wrote ─────────────────────────────────────────────────────
function tidy(s) {   // string-aware: drop trailing commas, escape raw line breaks inside strings
  let out = '', inStr = false, esc = false;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (inStr) {
      if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') inStr = false;
      out += c === '\n' ? '\\n' : c === '\r' ? '' : c === '\t' ? '\\t' : c; continue;
    }
    if (c === '"') inStr = true;
    if (c === ',') { let j = i + 1; while (j < s.length && /\s/.test(s[j])) j++; if (s[j] === '}' || s[j] === ']' || j >= s.length) continue; }
    out += c;
  }
  return out;
}
function scan(s) {   // → { end: index of the brace closing the first object or -1, stack, inStr, closes: [indices of } outside strings] }
  const stack = [], closes = []; let inStr = false, esc = false;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (inStr) { if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') inStr = false; continue; }
    if (c === '"') inStr = true;
    else if (c === '{' || c === '[') stack.push(c);
    else if (c === '}' || c === ']') { stack.pop(); if (c === '}') closes.push(i); if (!stack.length) return { end: i, stack, inStr, closes }; }
  }
  return { end: -1, stack, inStr, closes };
}
const closers = stack => [...stack].reverse().map(c => (c === '{' ? '}' : ']')).join('');
export function extractJson(text) {
  let s = String(text ?? '').replace(/^\uFEFF/, '').replace(/<think>[\s\S]*?<\/think>/gi, '').trim();
  const fence = s.match(/```(?:json5?|JSON)?\s*([\s\S]*?)```/);
  s = fence && fence[1].includes('{') ? fence[1] : s.replace(/```(?:json5?|JSON)?/g, '');
  const a = s.indexOf('{');
  if (a < 0) throw fail('The model answered without a JSON object', 'bad_json');
  s = s.slice(a);
  const parse = c => { for (const v of [c, tidy(c)]) try { const j = JSON.parse(v); if (j && typeof j === 'object' && !Array.isArray(j)) return j; } catch {} return null; };
  const sc = scan(s);
  if (sc.end >= 0) { const j = parse(s.slice(0, sc.end + 1)); if (j) return j; }
  // cut off mid-answer (token limit): close what is open, stepping back to the last complete object until it parses
  const first = parse(s + (sc.inStr ? '"' : '') + closers(sc.stack)); if (first) return first;
  for (const i of sc.closes.reverse().slice(0, 60)) { const head = s.slice(0, i + 1), j = parse(head + closers(scan(head).stack)); if (j) return j; }
  throw fail('The model answered with broken JSON', 'bad_json');
}

// ─── shape: never trust the answer ────────────────────────────────────────────────────────────
const str = (v, n = 300) => {
  if (v && typeof v === 'object' && !Array.isArray(v)) v = v.text ?? v.line ?? v.note ?? v.title ?? v.summary ?? '';
  return typeof v === 'string' || typeof v === 'number' ? String(v).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '').replace(/\s+/g, ' ').trim().slice(0, n) : '';
};
const list = (v, max, n = 300) => (Array.isArray(v) ? v : typeof v === 'string' && v.trim() ? [v] : []).map(x => str(x, n)).filter(Boolean).filter((x, i, a) => a.indexOf(x) === i).slice(0, max);
const num = (v, lo, hi, def) => { const x = typeof v === 'string' ? parseFloat(v) : v; return Number.isFinite(x) ? Math.min(hi, Math.max(lo, x)) : def; };
const pick = (v, set, def) => { const s = str(v, 40).toLowerCase(); return set.includes(s) ? s : def; };
const slug = (v, def) => str(v, 40).toLowerCase().replace(/[^a-z0-9_-]+/g, '-').replace(/^-+|-+$/g, '') || def;
const half = x => Math.max(1, Math.round(x * 2) / 2);

export function normalizeInput(raw = {}) {
  const r = raw && typeof raw === 'object' ? raw : {};
  const looks = (Array.isArray(r.looks) ? r.looks : []).map(l => ({ id: slug(l?.id, ''), label: str(l?.label, 120), ...(l?.family === 'motion' ? { family: 'motion' } : {}) })).filter(l => l.id).slice(0, 60);
  const langs = [...new Set((Array.isArray(r.languages) ? r.languages : [r.languages]).filter(l => l === 'ru' || l === 'en'))];
  const look = slug(r.look, 'auto');
  const out = {
    idea: String(typeof r.idea === 'string' ? r.idea : typeof r.topic === 'string' ? r.topic : '').trim().slice(0, 12000),
    format: r.format === '9:16' ? '9:16' : '16:9', duration: Math.round(num(r.duration, 15, 300, 60)),
    languages: langs.length ? langs : [r.uiLang === 'ru' ? 'ru' : 'en'],
    look: look === 'auto' || !looks.length || looks.some(l => l.id === look) ? look : 'auto',
    notes: String(typeof r.notes === 'string' ? r.notes : '').trim().slice(0, 3000),
    references: (Array.isArray(r.references) ? r.references : []).filter(x => x && typeof x === 'object').slice(0, 8).map(x => ({ id: str(x.id, 120), title: str(x.title, 200), author: str(x.author, 80), url: str(x.url, 300), poster: str(x.poster, 300),
      tags: list(x.tags, 12, 40), prompt: String(typeof x.prompt === 'string' ? x.prompt : '').slice(0, 8000), keep: str(x.keep, 1000) })),
    pack: r.pack && typeof r.pack === 'object' && (r.pack.title || r.pack.id || r.pack.notes) ? { id: str(r.pack.id, 80), title: str(r.pack.title, 120), notes: String(typeof r.pack.notes === 'string' ? r.pack.notes : '').slice(0, 3000) } : null,
    looks, uiLang: r.uiLang === 'ru' ? 'ru' : r.uiLang === 'en' ? 'en' : langs[0] || 'en',
  };
  // settings that only travel on to the job (from a style pack): never sent to the model
  if (typeof r.music === 'string' && r.music) out.music = str(r.music, 40);
  if (ARCS.includes(r.arc) && r.arc !== 'custom') out.arc = r.arc;
  if (typeof r.captions === 'boolean') out.captions = r.captions;
  if (r.voices && typeof r.voices === 'object') { const v = {}; for (const l of ['en', 'ru']) if (str(r.voices[l], 120)) v[l] = str(r.voices[l], 120); if (Object.keys(v).length) out.voices = v; }
  if (Array.isArray(r.library) && r.library.length) out.library = r.library.map(x => str(x, 80)).filter(x => /^[\w-]+$/.test(x)).slice(0, 12);
  for (const k of ['castIdeas', 'worldIdeas']) if (typeof r[k] === 'string' && r[k].trim()) out[k] = r[k].trim().slice(0, 3000);
  if (looks.find(l => l.id === out.look)?.family === 'motion') { out.format = '9:16'; out.languages = out.languages.slice(0, 1); }   // motion reels: vertical, one narration
  return out;
}

export function normalizeAngle(raw, i = 0, input = {}, o = {}) {   // o.loose: a user-edited outline may have empty lines
  const r = raw && typeof raw === 'object' ? raw : {}, dur = input.duration || 60, looks = input.looks || [];
  let structure = (Array.isArray(r.structure) ? r.structure : Array.isArray(r.scenes) ? r.scenes : []).filter(s => s && typeof s === 'object').map(s => ({
    beat: slug(s.beat, 'beat').slice(0, 20), summary: str(s.summary ?? s.what, 300), say_sample: str(s.say_sample ?? s.say, 320), visual_metaphor: str(s.visual_metaphor ?? s.visual, 320),
    seconds: num(s.seconds ?? s.sec, 1, 300, 0), pace: pick(s.pace, PACES, 'steady'),
  })).filter(s => o.loose || s.summary || s.say_sample || s.visual_metaphor).slice(0, o.loose ? 14 : 9);
  const missing = structure.filter(s => !s.seconds).length, known = structure.reduce((a, s) => a + s.seconds, 0);
  if (missing) { const each = Math.max(2, (dur - known) / missing); structure = structure.map(s => (s.seconds ? s : { ...s, seconds: each })); }
  const sum = structure.reduce((a, s) => a + s.seconds, 0);
  const k = !o.loose && sum && Math.abs(sum - dur) / dur > 0.15 ? dur / sum : 1;   // a plan far off the target length is rescaled, the proportions stay
  structure = structure.map(s => ({ ...s, seconds: half(s.seconds * k) }));
  const look = slug(r.look_suggestion?.id ?? (typeof r.look_suggestion === 'string' ? r.look_suggestion : ''), ''), sc = r.score && typeof r.score === 'object' ? r.score : {};
  return {
    id: slug(r.id, `a${i + 1}`), title: str(r.title, 120), pitch: str(r.pitch, 420),
    hook: { line: str(r.hook?.line ?? (typeof r.hook === 'string' ? r.hook : ''), 260), visual: str(r.hook?.visual, 320) },
    arc: pick(r.arc, ARCS, 'custom'), arc_note: str(r.arc_note, 300), structure, endings: list(r.endings ?? r.ending, 3, 260),
    look_suggestion: looks.some(l => l.id === look) || (!looks.length && look) ? { id: look, why: str(r.look_suggestion?.why, 240) } : null,
    score: Object.fromEntries(['hook', 'clarity', 'visual', 'novelty'].map(key => [key, Math.round(num(sc[key], 1, 5, 3))])),
  };
}
const total = a => Object.values(a.score).reduce((x, y) => x + y, 0);
export function normalizePlan(raw, input = {}) {
  const r = raw && typeof raw === 'object' ? raw : {}, seen = new Set();
  const angles = (Array.isArray(r.angles) ? r.angles : []).map((a, i) => normalizeAngle(a, i, input)).filter(a => a.title && a.structure.length >= 3).slice(0, 5)
    .map((a, i) => { let id = a.id; if (seen.has(id)) id = `a${i + 1}`; while (seen.has(id)) id += 'x'; seen.add(id); return { ...a, id }; });
  const rec = r.recommended && typeof r.recommended === 'object' ? r.recommended : { id: r.recommended };
  const best = angles.find(a => a.id === slug(rec.id, '')) || [...angles].sort((a, b) => total(b) - total(a))[0];
  return { angles, recommended: best ? { id: best.id, why: str(rec.why, 300) } : null, visual_metaphors: list(r.visual_metaphors, 12), hook_options: list(r.hook_options, 5, 260), risk_notes: list(r.risk_notes, 10, 400) };
}
export function emptyAngle(input = {}) {   // the hand-written plan when there is no key
  const beats = ['hook', 'setup', 'turn', 'proof', 'payoff'], dur = input.duration || 60, w = [0.1, 0.25, 0.25, 0.25, 0.15];
  return { id: 'manual', title: '', pitch: '', hook: { line: '', visual: '' }, arc: 'custom', arc_note: '', endings: [], look_suggestion: null, score: { hook: 3, clarity: 3, visual: 3, novelty: 3 },
    structure: beats.map((beat, i) => ({ beat, summary: '', say_sample: '', visual_metaphor: '', seconds: half(dur * w[i]), pace: i === 0 ? 'fast' : i === 2 ? 'pause' : 'steady' })) };
}

// ─── prompts (canonical; {{name}} placeholders) ───────────────────────────────────────────────
const ANGLE_SCHEMA = `{ "id": "a1", "title": "short name of the angle", "pitch": "1-2 sentences: why this angle works for this idea and viewer",
  "hook": { "line": "the exact words spoken in the first 3-5 seconds", "visual": "what is on screen and what moves in the first second" },
  "arc": "heartbeat" | "payoff" | "custom", "arc_note": "one line: where the tension is, where the turn is, what the payoff is",
  "structure": [ { "beat": "hook" | "setup" | "turn" | "escalation" | "proof" | "payoff" | "cta", "summary": "what happens and what changes, max 14 words",
      "say_sample": "one draft narration sentence", "visual_metaphor": "a concrete drawable picture with an action, max 16 words", "seconds": 8, "pace": "fast" | "steady" | "pause" } ],
  "endings": ["2-3 different last lines"], "look_suggestion": { "id": "a look id from the list", "why": "short reason" },
  "score": { "hook": 1-5, "clarity": 1-5, "visual": 1-5, "novelty": 1-5 } }`;
const CRAFT = `Craft rules (all of them are checked):
1. HOOK. The first 3-5 seconds decide everything. hook.line is at most 12 spoken words: a contradiction, a confession, a question the viewer has felt, or a visual paradox. Never a greeting, a definition or "in this video". hook.visual says what moves on screen in the first second.
2. ARC, not a list of facts: tension -> turn -> payoff. "heartbeat" = hook -> the common belief, broken in one sentence -> the hidden mechanism -> the aha -> a punchline plus an open question (explainers). "payoff" = setup -> escalation -> ironic payoff, a held reaction can be the joke (stories, comedy). Anything else is "custom" and arc_note explains it. Every scene changes something: what the viewer knows, the stakes, or the picture.
3. VISUAL METAPHOR for every key thesis: a concrete picture that can be drawn and animated, with who or what, doing what, and what changes on the key word. Good: "a phone battery drains above a sleeping figure", "one figure under a spotlight in the dark". Bad: "a graph", "icons", "abstract shapes", "text on screen", an illustration of the words.
4. RHYTHM. The scene seconds add up to the target length (within 10%). pace: "fast" (cuts, lists, escalation), "steady", "pause" (a held beat after the turn or before the payoff). Use at least one pause and one fast stretch, never three scenes in a row with the same pace and length. A say_sample must fit its seconds ({{wps}} words per second).
5. ENDINGS: 2-3 genuinely different options (an echo of the hook, an open question for the comments, a punchline that lands on an image).
6. HONEST FACTS. Never invent statistics, quotes, dates, prices or history. If a number matters and you are not sure of it, phrase it softly in the text and add "verify: ..." to risk_notes.
7. SELF-CHECK before you answer. For every scene ask: does something change on screen, is it concrete, would a viewer scrolling a feed stay? A scene with abstract talk, no change on screen, or a repeat of the previous beat is boring: rewrite it or merge it. What is still weak goes to risk_notes as "boring: ..." together with cliches, facts to verify and anything that may not fit the length.
8. REFERENCES AND PACK. Borrow from a reference only what its "keep" line says (order of elements, rhythm, camera move), never its content. Follow the style pack notes as standing instructions.`;
export const PROMPTS = {
  ideate: {
    system: `You are the story director of a small studio that makes short narrated motion videos: animated explainers and shorts drawn by code (characters, props, kinetic type, simple infographics, no filmed footage), one narrator, {{formatNote}}.
This is PLANNING ONLY. Turn the raw idea into exactly {{count}} angles for a human to choose from. Nobody writes the script yet.

Answer with ONE JSON object and nothing else: no markdown, no comments, no text around it. Shape:
{ "angles": [ ${ANGLE_SCHEMA} ],
  "recommended": { "id": "the id of the strongest angle", "why": "one sentence" },
  "visual_metaphors": ["4-8 more picture ideas for this topic that any angle could use"],
  "hook_options": ["3-5 alternative first lines"],
  "risk_notes": ["facts to verify, boring spots, cliches, things that may not fit the length"] }

The angles must differ in APPROACH, not in wording. Take a different one for each: a personal story, myth-busting, "what if", a step-by-step demo, a before -> after contrast, an investigation, the point of view of an object. If two angles could share one script, replace one of them.
Each angle has {{scenes}} scenes. A scene here is a block of the plan (it may become 2-3 shots later), so keep every field short.

${CRAFT}

Language: write titles, pitches, summaries, visual metaphors, notes and reasons in {{uiLanguage}}. Write hook.line, say_sample, endings and hook_options in {{narrationLanguage}}: they are narration drafts. JSON keys and the enum values (arc, beat, pace, look ids) stay in English.`,
    user: `{{brief}}

{{variation}}Return the JSON object now.`,
  },
  refine: {
    system: `You are the story director of a small studio that makes short narrated motion videos: animated explainers and shorts drawn by code (characters, props, kinetic type, simple infographics, no filmed footage), one narrator, {{formatNote}}.
This is PLANNING ONLY: a second pass on ONE angle the user has chosen and maybe edited by hand. Improve it, do not replace it with another idea.

Answer with ONE JSON object and nothing else: no markdown, no comments, no text around it. Shape:
{ "angle": ${ANGLE_SCHEMA},
  "changes": ["3-8 short lines: what you changed and why"],
  "risk_notes": ["facts to verify, spots that are still weak, things that may not fit the length"] }

What to do, in this order:
a. Apply the user's notes exactly. Their hand edits are decisions: keep their wording and order unless a note asks otherwise.
b. Tighten the hook: fewer words, a sharper contradiction, a first-second picture that moves.
c. Run the boring-scene check on every scene and rewrite or merge the weak ones (say which in "changes").
d. Fix the rhythm so the seconds add up to the target length, with a pause where the turn lands.
e. Keep the same id and {{scenes}} scenes.

${CRAFT}

Language: write the title, pitch, summaries, visual metaphors, changes and notes in {{uiLanguage}}. Write hook.line, say_sample and endings in {{narrationLanguage}}. JSON keys and the enum values stay in English.`,
    user: `{{brief}}

The chosen angle (with the user's edits):
{{angle}}

The user's notes for this pass: {{notes}}

Return the JSON object now.`,
  },
};
export const promptDoc = kind => `# ${kind} prompt (version ${PROMPT_VERSION})\n\nGenerated copy of \`PROMPTS.${kind}\` in the studio's \`lib/ideation.js\`: edit it there, then run \`node scripts/ideate.mjs prompts --write\`.\nPlaceholders in double braces are filled by \`lib/ideation.js\` at run time.\n\n## system\n\n${PROMPTS[kind].system}\n\n## user\n\n${PROMPTS[kind].user}\n`;
const fill = (tpl, vars) => tpl.replace(/\{\{(\w+)\}\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
const LANG = { ru: 'Russian', en: 'English' };

function briefText(input) {
  const lang = input.languages[0], wps = lang === 'ru' ? 2.1 : 2.5, fixed = input.look !== 'auto';
  const lines = [`Raw idea: ${input.idea}`,
    `Format: ${input.format === '9:16' ? '9:16 vertical (Shorts, Reels, TikTok)' : '16:9 horizontal (YouTube)'}`,
    `Target length: ${input.duration} s, about ${Math.round(input.duration * wps)} spoken words in ${LANG[lang]}`,
    `Narration language: ${input.languages.map(l => LANG[l]).join(' and ')}${input.languages.length > 1 ? ` (write the drafts in ${LANG[lang]})` : ''}`,
    fixed ? `Look: "${input.look}" is fixed by the user: use it in every look_suggestion and plan pictures that suit it` : 'Look: not chosen, suggest the best one for each angle'];
  if (input.looks.length) lines.push(`Available looks (id: what it is): ${input.looks.map(l => `${l.id}: ${l.label || l.id}`).join('; ')}`);
  if (input.notes) lines.push(`User notes: ${input.notes}`);
  if (input.pack?.title || input.pack?.notes) lines.push(`Style pack "${input.pack.title || 'untitled'}"${input.pack.notes ? `, standing instructions: ${input.pack.notes.slice(0, 1500)}` : ''}`);
  if (input.references.length) lines.push('References (borrow only what "keep" says):', ...input.references.map((r, i) =>
    `  ${i + 1}. ${r.title || 'untitled'}${r.tags.length ? ` [${r.tags.join(', ')}]` : ''}${r.keep ? `; keep: ${r.keep}` : ''}${r.prompt ? `; excerpt: ${r.prompt.replace(/\s+/g, ' ').slice(0, 700)}` : ''}`));
  return lines.join('\n');
}
const scenesFor = d => (d <= 30 ? '4-5' : d <= 75 ? '5-7' : '6-9');
function promptVars(input, lang) {
  const nl = input.languages[0];
  return { brief: briefText(input), count: 3, scenes: scenesFor(input.duration), wps: nl === 'ru' ? 'about 2' : 'about 2.5', uiLanguage: LANG[lang] || 'English', narrationLanguage: LANG[nl],
    formatNote: input.format === '9:16' ? 'vertical 9:16 for a phone feed, so the first second must stop the scroll' : 'horizontal 16:9' };
}
// what the answer depends on (job-only settings such as voices do not change the plan)
const cacheInput = i => ({ idea: i.idea, format: i.format, duration: i.duration, languages: i.languages, look: i.look, notes: i.notes, pack: i.pack && { title: i.pack.title, notes: i.pack.notes },
  references: i.references.map(r => ({ title: r.title, tags: r.tags, keep: r.keep, prompt: r.prompt.slice(0, 700) })), looks: i.looks.map(l => l.id) });
export const cacheKey = (kind, payload) => createHash('sha256').update(JSON.stringify([kind, PROMPT_VERSION, payload])).digest('hex');

// ─── the call: free models only, fallback chain ───────────────────────────────────────────────
async function callModel(model, messages, o, mode) {
  assertFree(model);
  const ctrl = new AbortController(), timer = setTimeout(() => ctrl.abort(), o.timeoutMs || +process.env.TVHEAD_IDEATION_TIMEOUT || 90000);
  const stop = () => ctrl.abort(); o.signal?.addEventListener('abort', stop, { once: true });
  try {
    const res = await (o.fetch || globalThis.fetch)(`${API}/chat/completions`, { method: 'POST', signal: ctrl.signal,
      headers: { Authorization: `Bearer ${o.apiKey}`, 'Content-Type': 'application/json', 'X-Title': 'tvhead studio' },
      body: JSON.stringify({ model, messages, temperature: o.temperature ?? 0.9, max_tokens: o.maxTokens || 8000,
        ...(mode < 1 ? { response_format: { type: 'json_object' } } : {}), ...(mode < 2 ? { reasoning: { enabled: false } } : {}) }) });   // no thinking: free reasoning models otherwise burn the whole budget and answer with nothing
    const text = await res.text();
    if (!res.ok) throw fail(`HTTP ${res.status}`, `http_${res.status}`, { status: res.status, detail: text.slice(0, 200) });
    let data; try { data = JSON.parse(text); } catch { throw fail('The provider answered with something that is not JSON', 'bad_json'); }
    if (data.error) throw fail(`provider error ${data.error.code || ''}`.trim(), `http_${data.error.code || 502}`, { status: +data.error.code || 502, detail: String(data.error.message || '').slice(0, 200) });
    const content = data.choices?.[0]?.message?.content;
    const body = typeof content === 'string' ? content : Array.isArray(content) ? content.map(c => c?.text || '').join('') : '';
    if (!body.trim()) throw fail('The model answered with nothing', 'empty');
    return { body, served: typeof data.model === 'string' ? data.model : model };
  } catch (e) {
    if (e.ideation) throw e;
    if (o.signal?.aborted) throw fail('Cancelled', 'cancelled');
    throw ctrl.signal.aborted ? fail('The model did not answer in time', 'timeout') : fail(`network: ${e.message}`, 'network');
  } finally { clearTimeout(timer); o.signal?.removeEventListener('abort', stop); }
}
// → { value: validate(json), model, served, attempts, tried: [{ model, error }] }; the next model on 429 / 402 / 5xx / timeout / empty or unusable JSON
export async function chat(messages, opts = {}) {
  const apiKey = opts.apiKey ?? process.env.OPENROUTER_API_KEY;
  if (!apiKey) throw fail('No OPENROUTER_API_KEY: add it to the studio .env (free key from openrouter.ai/keys) and restart the app', 'no_key');
  const models = await modelChain(opts), tried = [];
  if (!models.length) throw fail('No free model is configured for planning', 'no_models');
  let attempts = 0;
  for (const model of models) {
    for (const mode of [0, 1, 2]) {   // a model that rejects the request (HTTP 400) is asked again without response_format, then without the reasoning switch
      if (opts.signal?.aborted) throw fail('Cancelled', 'cancelled');
      attempts++; opts.onAttempt?.({ model, attempt: attempts, of: models.length });
      try {
        const t0 = Date.now(), { body, served } = await callModel(model, messages, { ...opts, apiKey }, mode);
        const value = (opts.validate || (x => x))(extractJson(body));
        Object.assign(lastAnswer, { model, served, at: new Date().toISOString() });
        if (!opts.models && Date.now() - t0 < 45000) try { writeJson(path.join(cacheRoot(opts), 'ideation-last.json'), { model, served, at: Date.now() }); } catch {}
        return { value, model, served, attempts, tried };
      } catch (e) {
        if (e.code === 'cancelled' || e.code === 'paid_model') throw e;
        if (e.status === 401) throw fail('OpenRouter rejected the key: check OPENROUTER_API_KEY in the studio .env', 'bad_key');
        if (e.status === 403 && /security policy|access denied|not available in your (region|country)/i.test(e.detail || '')) throw fail('OpenRouter refuses this network (HTTP 403, usually a region block): start the app with HTTPS_PROXY=http://host:port set, or turn on a VPN', 'blocked');
        tried.push({ model, error: e.code || 'error', ...(e.detail ? { detail: e.detail } : {}) });
        if (e.status === 400 && mode < 2) continue;
        failed.set(model, Date.now() + COOLDOWN); break;
      }
    }
  }
  throw fail(`All free models failed (${tried.map(x => `${x.model}: ${x.error}`).join('; ')}). They are often rate-limited: try again in a few minutes`, 'all_failed', { tried, attempts });
}

async function cached(kind, payload, opts, run) {
  const file = path.join(cacheRoot(opts), 'ideation', `${cacheKey(kind, payload)}.json`);
  if (!opts.fresh && opts.cache !== false) { const hit = readJson(file); if (hit?.result) return { ...hit.result, model: hit.model, served: hit.served, attempts: 0, cached: true, ms: 0, tried: [] }; }
  const t0 = Date.now(), r = await run();
  if (opts.cache !== false) try { writeJson(file, { kind, at: new Date().toISOString(), model: r.model, served: r.served, result: r.value }); } catch {}
  return { ...r.value, model: r.model, served: r.served, attempts: r.attempts, cached: false, ms: Date.now() - t0, tried: r.tried };
}

export async function ideate(rawInput, opts = {}) {
  const input = normalizeInput({ ...rawInput, uiLang: rawInput?.uiLang || opts.lang }), lang = opts.lang === 'ru' || opts.lang === 'en' ? opts.lang : input.uiLang;
  if (!input.idea) throw fail('The idea is empty', 'no_idea');
  const count = Math.round(num(opts.count, 3, 5, 3)), avoid = list(opts.avoid, 12, 120), vars = { ...promptVars(input, lang), count };
  vars.variation = avoid.length ? `This is round ${(+opts.seed || 0) + 1}. The user has already seen these angles and wants OTHER approaches, so do not repeat them: ${avoid.map(x => `"${x}"`).join(', ')}.\n\n` : '';
  const messages = [{ role: 'system', content: fill(PROMPTS.ideate.system, vars) }, { role: 'user', content: fill(PROMPTS.ideate.user, vars) }];
  return cached('ideate', { input: cacheInput(input), lang, count, seed: +opts.seed || 0, avoid }, opts, () => chat(messages, { ...opts, validate: j => {
    const plan = normalizePlan(j, input);
    if (plan.angles.length < 2) throw fail('The answer has fewer than two usable angles', 'bad_shape');
    return plan;
  } }));
}

// plan: an ideate() result or a stored plan record; edits: the user's version of the angle (whole or partial)
export function findAngle(plan, angleId) {
  if (!plan) return null;
  if (plan.angle && (!angleId || plan.angle.id === angleId)) return plan.angle;
  const pools = [plan.angles, ...[...(plan.rounds || [])].reverse().map(r => r.result?.angles || (r.result?.angle ? [r.result.angle] : []))].filter(Array.isArray);
  for (const p of pools) { const a = p.find(x => x?.id === angleId); if (a) return a; }
  return null;
}
export async function refine(plan, { angleId, notes, edits } = {}, opts = {}) {
  const input = normalizeInput({ ...(opts.input || plan?.input || {}), uiLang: opts.input?.uiLang || plan?.input?.uiLang || opts.lang }), lang = opts.lang === 'ru' || opts.lang === 'en' ? opts.lang : input.uiLang;
  const base = findAngle(plan, angleId) || (edits && typeof edits === 'object' ? edits : null);
  if (!base) throw fail(`No angle "${angleId}" in this plan`, 'no_angle');
  const angle = normalizeAngle({ ...base, ...(edits && typeof edits === 'object' ? edits : {}) }, 0, input, { loose: true }), note = String(notes || '').trim().slice(0, 2000);
  const vars = { ...promptVars(input, lang), angle: JSON.stringify(angle, null, 1), notes: note || 'none: do the checks and tighten it', scenes: `${Math.max(3, angle.structure.length - 1)}-${Math.min(9, angle.structure.length + 1)}` };
  const messages = [{ role: 'system', content: fill(PROMPTS.refine.system, vars) }, { role: 'user', content: fill(PROMPTS.refine.user, vars) }];
  return cached('refine', { input: cacheInput(input), lang, angle, notes: note, seed: +opts.seed || 0 }, opts, () => chat(messages, { ...opts, temperature: opts.temperature ?? 0.6, validate: j => {
    const a = normalizeAngle(j.angle && typeof j.angle === 'object' ? j.angle : j, 0, input);
    if (!a.structure.length || a.structure.length < Math.min(3, angle.structure.length)) throw fail('The improved angle lost its scenes', 'bad_shape');
    return { angle: { ...a, id: angle.id, title: a.title || angle.title, pitch: a.pitch || angle.pitch, hook: { line: a.hook.line || angle.hook.line, visual: a.hook.visual || angle.hook.visual },
      endings: a.endings.length ? a.endings : angle.endings, look_suggestion: a.look_suggestion || angle.look_suggestion }, changes: list(j.changes, 8, 300), risk_notes: list(j.risk_notes, 10, 400) };
  } }));
}

// ─── the brief (no LLM): what POST /api/jobs takes ────────────────────────────────────────────
export function rhythmOf(structure, target) {
  let at = 0;
  const scenes = structure.map(s => { const o = { beat: s.beat, start: at, seconds: s.seconds, pace: s.pace }; at += s.seconds; return o; });
  const runs = []; for (const s of scenes) { const last = runs.at(-1); if (last && last.pace === s.pace) last.end = s.start + s.seconds; else runs.push({ pace: s.pace, start: s.start, end: s.start + s.seconds }); }
  return { total: at, target, scenes, note: runs.map(r => `${r.pace} ${r.start}-${r.end}s`).join(' -> ') };
}
export function buildBrief(rawInput, rawAngle, extras = {}) {
  const input = normalizeInput({ ...rawInput, ...(extras.overrides || {}), looks: rawInput?.looks }), angle = normalizeAngle(rawAngle, 0, input, { loose: true });
  angle.structure = angle.structure.filter(s => s.summary || s.say_sample || s.visual_metaphor);
  const motion = id => input.looks.find(l => l.id === id)?.family === 'motion';
  const look = input.look !== 'auto' ? input.look : angle.look_suggestion?.id || 'doodle';
  const format = motion(look) ? '9:16' : input.format, languages = motion(look) ? input.languages.slice(0, 1) : input.languages;
  const hook = { line: str(extras.hookLine, 260) || angle.hook.line, visual: angle.hook.visual };
  const ending = str(typeof extras.ending === 'number' ? angle.endings[extras.ending] : extras.ending, 260) || angle.endings[0] || '';
  const arc = ['heartbeat', 'payoff'].includes(extras.arc) ? extras.arc : input.arc || (angle.arc === 'custom' ? 'auto' : angle.arc);
  const rhythm = rhythmOf(angle.structure, input.duration), risks = list(extras.risk_notes, 10, 400), pool = list(extras.visual_metaphors, 12);
  const refs = input.references.map(({ id, title, author, url, poster, tags, prompt, keep }) => ({ id, title, author, url, poster, tags, prompt, keep }));
  const lines = [
    input.notes, input.pack?.notes && `Style pack "${input.pack.title}": ${input.pack.notes}`,
    'APPROVED PLAN (the user chose and edited it in the Plan tab; keep the angle, the hook, the order and the rhythm, improve the wording; a plan scene is a block that may become 2-3 story scenes; the whole plan is in brief.plan):',
    angle.title && `Angle: ${angle.title}${angle.pitch ? `. ${angle.pitch}` : ''}`,
    (hook.line || hook.visual) && `Hook (first 3-5 s): "${hook.line}"${hook.visual ? ` | on screen: ${hook.visual}` : ''}`,
    angle.arc_note && `Arc: ${angle.arc}. ${angle.arc_note}`,
    ...angle.structure.map((s, i) => `${i + 1}. [${s.beat}, ${s.seconds}s, ${s.pace}] ${s.summary}${s.say_sample ? ` | say: "${s.say_sample}"` : ''}${s.visual_metaphor ? ` | picture: ${s.visual_metaphor}` : ''}`),
    rhythm.scenes.length && `Rhythm: ${rhythm.note} (plan ${rhythm.total}s, target ${input.duration}s)`,
    ending && `Ending: "${ending}"`,
    risks.length && `Check before writing: ${risks.join(' / ')}`,
    refs.length && `References: ${refs.map(r => `${r.title || r.id}${r.keep ? ` (keep: ${r.keep})` : ''}`).join('; ')}`,
  ].filter(Boolean);
  const brief = {
    topic: input.idea, languages, format, duration: input.duration, look, arc, notes: lines.join('\n').slice(0, 4000),
    plan: { version: 1, idea: input.idea, angle: { id: angle.id, title: angle.title, pitch: angle.pitch, arc: angle.arc, arc_note: angle.arc_note }, hook, structure: angle.structure, rhythm, ending, endings: angle.endings,
      visual_metaphors: pool, risk_notes: risks, model: extras.model || null, rounds: +extras.rounds || 0 },
    references: refs, pack: input.pack ? { id: input.pack.id, title: input.pack.title } : null, uiLang: input.uiLang,
  };
  for (const k of ['music', 'captions', 'voices', 'library', 'castIdeas', 'worldIdeas']) if (input[k] !== undefined) brief[k] = input[k];
  if (['cli', 'session', 'codex'].includes(extras.engine)) brief.engine = extras.engine;
  if (typeof extras.autoRender === 'boolean') brief.autoRender = extras.autoRender;
  if (!brief.pack) delete brief.pack;
  return brief;
}

// ─── plan store: <studio>/plans/<id>/plan.json ────────────────────────────────────────────────
// { id, createdAt, updatedAt, input, rounds: [{ kind: 'ideate'|'refine', at, model, result }], chosen, angle, brief, jobId, status: 'ideating'|'angles'|'refining'|'brief'|'sent'|'error', error }
export const ID_RE = /^[\w-]+$/;
export const plansDir = (studio = STUDIO) => path.join(studio, 'plans');
const planFile = (id, studio) => path.join(plansDir(studio), id, 'plan.json');
export function createPlan(rawInput, studio = STUDIO, extra = {}) {
  const input = normalizeInput(rawInput), now = new Date().toISOString();
  const plan = { id: `p${Date.now().toString(36)}-${randomBytes(3).toString('hex')}`, createdAt: now, updatedAt: now, input, rounds: [], chosen: null, angle: null, brief: null, jobId: null, status: 'angles', error: null, ...extra };
  writeJson(planFile(plan.id, studio), plan);
  return plan;
}
export const readPlan = (id, studio = STUDIO) => (ID_RE.test(String(id)) ? readJson(planFile(id, studio)) : null);
export function savePlan(plan, studio = STUDIO) { plan.updatedAt = new Date().toISOString(); writeJson(planFile(plan.id, studio), plan); return plan; }
export function listPlans(studio = STUDIO) {
  const dir = plansDir(studio);
  if (!existsSync(dir)) return [];
  return readdirSync(dir).filter(d => ID_RE.test(d)).map(d => readJson(planFile(d, studio))).filter(p => p && p.id).sort((a, b) => String(b.createdAt).localeCompare(String(a.createdAt)));
}
export function deletePlan(id, studio = STUDIO) {
  if (!ID_RE.test(String(id)) || !existsSync(planFile(id, studio))) return false;
  rmSync(path.join(plansDir(studio), id), { recursive: true, force: true }); return true;
}
const meta = r => ({ model: r.model, served: r.served, attempts: r.attempts, cached: r.cached, ms: r.ms, tried: (r.tried || []).map(x => ({ model: x.model, error: x.error })) });
// the steps both the app and the CLI run; each mutates the plan and returns it (the caller saves)
export async function runIdeate(plan, opts = {}) {
  const seen = plan.rounds.filter(r => r.kind === 'ideate'), avoid = seen.flatMap(r => (r.result?.angles || []).map(a => a.title));
  const r = await ideate(plan.input, { lang: plan.input.uiLang, ...opts, seed: opts.seed ?? seen.length, avoid });
  plan.rounds.push({ kind: 'ideate', at: new Date().toISOString(), ...meta(r), result: { angles: r.angles, recommended: r.recommended, visual_metaphors: r.visual_metaphors, hook_options: r.hook_options, risk_notes: r.risk_notes } });
  return plan;
}
export function chooseAngle(plan, angleId, edited) {
  const base = edited && typeof edited === 'object' ? edited : findAngle({ rounds: plan.rounds }, angleId) || (plan.angle?.id === angleId ? plan.angle : null);
  if (!base) throw fail(`No angle "${angleId}" in this plan`, 'no_angle');
  plan.angle = { ...normalizeAngle(base, 0, plan.input, { loose: true }), id: slug(angleId, 'manual') }; plan.chosen = plan.angle.id;
  return plan;
}
export async function runRefine(plan, notes, opts = {}) {
  if (!plan.angle) throw fail('Choose an angle first', 'no_angle');
  const n = plan.rounds.filter(r => r.kind === 'refine').length;
  const r = await refine(plan, { angleId: plan.chosen, notes, edits: plan.angle }, { lang: plan.input.uiLang, ...opts, seed: opts.seed ?? n });
  plan.rounds.push({ kind: 'refine', at: new Date().toISOString(), ...meta(r), angleId: plan.chosen, notes: String(notes || '').slice(0, 2000), result: { angle: r.angle, changes: r.changes, risk_notes: r.risk_notes } });
  plan.angle = r.angle;
  return plan;
}
export function planBrief(plan, extras = {}) {
  if (!plan.angle) throw fail('Choose an angle first', 'no_angle');
  const ideas = plan.rounds.filter(r => r.kind === 'ideate'), last = plan.rounds.at(-1);
  const risks = [...plan.rounds.filter(r => r.kind === 'refine' && r.angleId === plan.chosen).slice(-1).flatMap(r => r.result?.risk_notes || []), ...ideas.slice(-1).flatMap(r => r.result?.risk_notes || [])];
  plan.brief = buildBrief(plan.input, plan.angle, { risk_notes: risks, visual_metaphors: ideas.slice(-1).flatMap(r => r.result?.visual_metaphors || []), model: last?.served || last?.model || null, rounds: plan.rounds.length, ...extras });
  return plan;
}
