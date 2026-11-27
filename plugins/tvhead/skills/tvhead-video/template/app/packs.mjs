// Style packs: a saved production recipe (look, format, length, narration, music, arc, captions, library cards, standing notes,
// motion references) that the Plan tab applies in one click, so a series is made the same way every time.
//   packs/packs.json  { items: [{ id, title, description, look, theme, format, duration, languages, music, arc, captions, voices,
//                                library: [cardId], castIdeas, worldIdeas, notes, references, builtin, createdAt }] }
// Library ids are kept as saved; cards that no longer exist are dropped when a pack is read (see `missing`).
// The folder can be moved with TVHEAD_PACKS_DIR or setPacksDir() (tests).
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { STUDIO, getJob, jobDir, readJson, writeJson } from './jobs.mjs';
import { LOOKS, THEMES } from '../lib/story.mjs';
import { MUSIC_PRESETS } from '../lib/music.mjs';
import { MOTION_STYLES, isMotionLook } from './motion.mjs';
import { listLibrary } from './library.mjs';

let DIR = null;
export const setPacksDir = d => { DIR = d ? path.resolve(d) : null; };
export const packsDir = () => DIR || (process.env.TVHEAD_PACKS_DIR ? path.resolve(process.env.TVHEAD_PACKS_DIR) : path.join(STUDIO, 'packs'));
const file = () => path.join(packsDir(), 'packs.json');
const has = (o, k) => typeof k === 'string' && Object.prototype.hasOwnProperty.call(o, k);
const clip = (v, n) => (typeof v === 'string' || typeof v === 'number' ? String(v) : '').slice(0, n);
const bad = (msg, code) => Object.assign(new Error(msg), { code });
const ID = /^[\w-]{1,80}$/;

function load() { const d = readJson(file(), null); return Array.isArray(d?.items) ? d.items.filter(p => p && ID.test(String(p.id || ''))) : []; }
function save(items) { mkdirSync(packsDir(), { recursive: true }); writeJson(file(), { items }); }
const newId = () => `pack-${Date.now().toString(36)}${Math.floor(Math.random() * 1e6).toString(36)}`;

// every field validated and clamped; unknown fields are dropped
export function normalizePack(b) {
  b = b && typeof b === 'object' ? b : {};
  const look = has(LOOKS, b.look) || isMotionLook(b.look) ? b.look : 'doodle', motion = isMotionLook(look);
  let languages = [...new Set((Array.isArray(b.languages) ? b.languages : []).filter(l => l === 'en' || l === 'ru'))];
  if (!languages.length) languages = ['ru'];
  if (motion) languages = languages.slice(0, 1);   // motion reels are vertical and voiced in one language (same rule as POST /api/jobs)
  const v = b.voices && typeof b.voices === 'object' ? b.voices : {}, voices = {};
  for (const l of ['en', 'ru']) { const id = clip(v[l], 80).trim(); if (id) voices[l] = id; }
  const d = Math.round(+b.duration);
  return {
    title: clip(b.title, 400).trim().slice(0, 120), description: clip(b.description, 1200).trim().slice(0, 400),
    look, theme: motion ? null : has(THEMES, b.theme) ? b.theme : LOOKS[look].theme || 'paper',
    format: b.format === '9:16' || motion ? '9:16' : '16:9', duration: Math.min(300, Math.max(15, Number.isFinite(d) ? d : 60)),
    languages, music: has(MUSIC_PRESETS, b.music) || b.music === 'none' ? b.music : 'auto', arc: ['heartbeat', 'payoff'].includes(b.arc) ? b.arc : 'auto',
    captions: !!b.captions, voices,
    library: [...new Set((Array.isArray(b.library) ? b.library : []).filter(x => typeof x === 'string' && ID.test(x)))].slice(0, 12),
    castIdeas: clip(b.castIdeas, 3000), worldIdeas: clip(b.worldIdeas, 3000), notes: clip(b.notes, 4000),
    references: (Array.isArray(b.references) ? b.references : []).filter(r => r && typeof r === 'object').slice(0, 8).map(r => ({ id: clip(r.id, 120), title: clip(r.title, 200), author: clip(r.author, 80), url: clip(r.url, 300), poster: clip(r.poster, 300),
      tags: Array.isArray(r.tags) ? r.tags.slice(0, 12).map(x => clip(x, 40)) : [], prompt: clip(r.prompt, 8000), keep: clip(r.keep, 1000) })),
  };
}
const FIELDS = Object.keys(normalizePack({}));

// what the UI gets: only the cards that still exist, a label for the look and a cover picture
export function resolvePack(p, lib = listLibrary()) {
  const cards = (p.library || []).map(id => lib.find(c => c.id === id)).filter(Boolean);
  const withImg = cards.find(c => c.images?.length);
  return { ...p, library: cards.map(c => c.id), missing: (p.library || []).length - cards.length,
    libraryItems: cards.map(c => ({ id: c.id, kind: c.kind, title: c.title, image: c.images?.[0] ? `/files/${c.images[0]}` : null })),
    lookLabel: LOOKS[p.look]?.label || MOTION_STYLES[p.look]?.label || p.look,
    cover: withImg ? `/files/${withImg.images[0]}` : existsSync(path.join(STUDIO, 'app', 'ui', `look-${p.look}.jpg`)) ? `/ui/look-${p.look}.jpg` : null };
}
export const listPacks = lib => { lib ??= listLibrary(); return load().map(p => resolvePack(p, lib)); };
export const getPack = id => load().find(p => p.id === id) || null;

export function createPack(b, extra = {}) {
  const p = normalizePack(b);
  if (!p.title) throw bad('Give the pack a name', 'pack_title');
  const pack = { id: newId(), ...p, builtin: false, ...extra, createdAt: new Date().toISOString() };
  save([pack, ...load()]);
  return pack;
}
export function updatePack(id, patch) {
  const items = load(), i = items.findIndex(p => p.id === id);
  if (i < 0) throw bad('No such pack', 'pack_not_found');
  patch = patch && typeof patch === 'object' ? patch : {};
  const merged = { ...items[i] }; for (const k of FIELDS) if (patch[k] !== undefined) merged[k] = patch[k];
  if (patch.look !== undefined && patch.look !== items[i].look && patch.theme === undefined) merged.theme = null;   // a new look brings its own palette
  const p = normalizePack(merged);
  if (!p.title) throw bad('Give the pack a name', 'pack_title');
  items[i] = { ...items[i], ...p, updatedAt: new Date().toISOString() };
  save(items); return items[i];
}
export function deletePack(id) {
  const items = load();
  if (!items.some(p => p.id === id)) return false;
  save(items.filter(p => p.id !== id)); return true;
}
export function duplicatePack(id, title) {
  const src = getPack(id);
  if (!src) throw bad('No such pack', 'pack_not_found');
  return createPack({ ...src, title: clip(title, 120).trim() || `${src.title} (copy)`.slice(0, 120) });
}
// the recipe of an existing job: everything in its brief except the topic
export function packFromJob(jobId, title) {
  if (!ID.test(String(jobId || ''))) throw bad('No such job', 'job_not_found');
  const b = readJson(path.join(jobDir(jobId), 'brief.json')) || getJob(jobId)?.brief;
  if (!b) throw bad('No such job', 'job_not_found');
  const topic = clip(b.topic, 300).trim();
  return createPack({ ...b, title: clip(title, 120).trim() || topic.slice(0, 80) || jobId,
    description: topic ? (b.uiLang === 'ru' ? `По ролику «${topic.slice(0, 200)}»` : `From the video “${topic.slice(0, 200)}”`) : '',
    library: (Array.isArray(b.libraryItems) ? b.libraryItems : []).map(it => it?.id) });
}
export function exportPack(id) {
  const p = getPack(id);
  if (!p) throw bad('No such pack', 'pack_not_found');
  return { kind: 'tvhead-pack', version: 1, ...Object.fromEntries(FIELDS.map(k => [k, p[k]])) };
}
export function importPack(obj) {
  if (obj && typeof obj === 'object' && obj.pack && typeof obj.pack === 'object') obj = obj.pack;   // a wrapped file is fine too
  if (!obj || typeof obj !== 'object' || Array.isArray(obj) || !clip(obj.title, 120).trim()) throw bad('This file is not a style pack', 'pack_bad_file');
  return createPack(obj);
}

// built-in packs (app/seed/packs.json): added once, then they are ordinary packs the user can edit or delete
export function seedPacks() {
  const flag = path.join(packsDir(), '.seeded-v1'), seed = readJson(path.join(STUDIO, 'app', 'seed', 'packs.json'));
  if (!seed || !Array.isArray(seed.items) || existsSync(flag)) return 0;
  mkdirSync(packsDir(), { recursive: true });
  const items = load(), have = new Set(items.map(p => p.seed).filter(Boolean)), add = [];
  for (const s of seed.items) {
    if (!s?.key || have.has(s.key)) continue;
    add.push({ id: `pack-seed-${s.key}`, ...normalizePack(s), seed: s.key, builtin: true, createdAt: new Date().toISOString() });
  }
  save([...items, ...add]); writeFileSync(flag, new Date().toISOString());
  return add.length;
}

export async function init() { const n = seedPacks(); if (n) console.log(`  packs: +${n} built-in style packs`); }

export async function route({ res, p, M, send, body }) {
  if (p !== '/api/packs' && !p.startsWith('/api/packs/')) return false;
  const one = id => resolvePack(getPack(id));
  if (M === 'GET' && p === '/api/packs') return send(res, 200, listPacks()), true;
  if (M === 'POST' && p === '/api/packs') return send(res, 200, resolvePack(createPack(await body()))), true;
  if (M === 'POST' && p === '/api/packs/from-job') {
    const b = await body();
    try { return send(res, 200, resolvePack(packFromJob(b.jobId, b.title))), true; }
    catch (e) { if (e.code === 'job_not_found') return send(res, 404, { error: e.message, code: e.code }), true; throw e; }
  }
  if (M === 'POST' && p === '/api/packs/import') return send(res, 200, resolvePack(importPack((await body()).pack))), true;
  const m = p.match(/^\/api\/packs\/([\w-]{1,80})(?:\/(delete|duplicate|export))?$/);
  if (!m) return send(res, 404, { error: 'not found' }), true;
  const [, id, action] = m;
  if (!getPack(id)) return send(res, 404, { error: 'No such pack', code: 'pack_not_found' }), true;
  if (M === 'GET' && action === 'export') {
    const data = exportPack(id), name = id.replace(/[^\w-]/g, '');
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Disposition': `attachment; filename="${name}.json"`, 'Cache-Control': 'no-store' });
    return res.end(JSON.stringify(data, null, 2)), true;
  }
  if (M === 'GET' && !action) return send(res, 200, one(id)), true;
  if (M !== 'POST' || action === 'export') return send(res, 404, { error: 'not found' }), true;
  if (action === 'delete') return send(res, 200, { ok: deletePack(id) }), true;
  if (action === 'duplicate') return send(res, 200, resolvePack(duplicatePack(id, (await body()).title))), true;
  return send(res, 200, resolvePack(updatePack(id, await body()))), true;
}
