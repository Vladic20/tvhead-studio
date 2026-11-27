// Style packs (app/packs.mjs): validation, CRUD, from-job, import/export, seeding. Storage goes to a temporary folder; no network.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, rmSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { STUDIO, EPISODES, readJson } from '../app/jobs.mjs';
import { LOOKS } from '../lib/story.mjs';
import { MUSIC_PRESETS } from '../lib/music.mjs';
import { isMotionLook } from '../app/motion.mjs';
import * as packs from '../app/packs.mjs';

const tmp = mkdtempSync(path.join(os.tmpdir(), 'tvh-packs-'));
const jobId = `_test-packs-${Math.random().toString(36).slice(2, 8)}`, jobPath = path.join(EPISODES, jobId);
packs.setPacksDir(tmp);
after(() => { packs.setPacksDir(null); rmSync(tmp, { recursive: true, force: true }); rmSync(jobPath, { recursive: true, force: true }); });
const fresh = name => { const d = path.join(tmp, name); mkdirSync(d, { recursive: true }); packs.setPacksDir(d); return d; };

// route() against a fake request/response
async function call(M, p, data) {
  const out = { code: 0, body: null, headers: {} };
  const res = { writeHead(c, hd) { out.code = c; out.headers = hd || {}; }, end(s) { out.body = JSON.parse(s); } };
  const send = (r, code, body) => { out.code = code; out.body = body; };
  let handled;
  try { handled = await packs.route({ req: {}, res, url: new URL(p, 'http://x'), p, M, send, body: async () => data || {}, STUDIO }); }
  catch (e) { handled = true; out.code = e.code ? 400 : 500; out.body = { error: e.message, code: e.code }; }   // what server.mjs does with a throw
  return { handled, ...out };
}

test('normalizePack validates and clamps every field', () => {
  const p = packs.normalizePack({ title: '  ' + 'x'.repeat(300), description: 'd'.repeat(900), look: 'nope', theme: 'nope', format: '4:3', duration: 9999, languages: ['de', 'ru', 'ru', 'en', 7],
    music: 'polka', arc: 'zigzag', captions: 'yes', voices: { en: ' abc ', ru: '', de: 'zzz', __proto__: { x: 1 } }, library: ['a-1', 'a-1', '../etc', 5, 'b_2', ...Array.from({ length: 20 }, (_, i) => `c-${i}`)],
    castIdeas: 'c'.repeat(5000), worldIdeas: 'w'.repeat(5000), notes: 'n'.repeat(9000), evil: '<script>',
    references: [...Array.from({ length: 12 }, (_, i) => ({ id: `r${i}`, title: 't'.repeat(500), tags: Array.from({ length: 30 }, () => 'g'.repeat(99)), prompt: 'p'.repeat(20000), extra: 1 })), 'junk', null] });
  assert.equal(p.title.length, 120); assert.equal(p.description.length, 400);
  assert.equal(p.look, 'doodle'); assert.equal(p.theme, LOOKS.doodle.theme); assert.equal(p.format, '16:9'); assert.equal(p.duration, 300);
  assert.deepEqual(p.languages, ['ru', 'en']); assert.equal(p.music, 'auto'); assert.equal(p.arc, 'auto'); assert.equal(p.captions, true);
  assert.deepEqual(p.voices, { en: 'abc' });
  assert.equal(p.library.length, 12); assert.deepEqual(p.library.slice(0, 3), ['a-1', 'b_2', 'c-0']);
  assert.equal(p.castIdeas.length, 3000); assert.equal(p.worldIdeas.length, 3000); assert.equal(p.notes.length, 4000);
  assert.equal(p.references.length, 8);
  assert.deepEqual(Object.keys(p.references[0]), ['id', 'title', 'author', 'url', 'poster', 'tags', 'prompt', 'keep']);
  assert.equal(p.references[0].title.length, 200); assert.equal(p.references[0].tags.length, 12); assert.equal(p.references[0].tags[0].length, 40); assert.equal(p.references[0].prompt.length, 8000);
  assert.equal('evil' in p, false);

  const d = packs.normalizePack();
  assert.deepEqual([d.look, d.format, d.duration, d.music, d.arc, d.captions], ['doodle', '16:9', 60, 'auto', 'auto', false]);
  assert.deepEqual(d.languages, ['ru']); assert.deepEqual(d.library, []); assert.deepEqual(d.references, []);
  assert.equal(packs.normalizePack({ duration: 3 }).duration, 15);
  assert.equal(packs.normalizePack({ duration: 'abc' }).duration, 60);
  assert.equal(packs.normalizePack({ look: 'constructor' }).look, 'doodle');   // not fooled by Object.prototype
  assert.equal(packs.normalizePack({ music: 'toString' }).music, 'auto');
  assert.equal(packs.normalizePack({ music: 'none' }).music, 'none');
  assert.equal(packs.normalizePack({ title: { a: 1 } }).title, '');

  const mo = packs.normalizePack({ look: 'motion-tower', format: '16:9', languages: ['en', 'ru'] });   // motion looks: vertical, one language
  assert.equal(isMotionLook(mo.look), true); assert.equal(mo.format, '9:16'); assert.deepEqual(mo.languages, ['en']); assert.equal(mo.theme, null);
  const mk = packs.normalizePack({ look: 'marker', music: 'upbeat', arc: 'payoff', format: '9:16', duration: 45.4 });
  assert.deepEqual([mk.look, mk.theme, mk.music, mk.arc, mk.format, mk.duration], ['marker', LOOKS.marker.theme, 'upbeat', 'payoff', '9:16', 45]);
});

test('resolvePack drops cards that are gone and picks a cover', () => {
  const lib = [{ id: 'character-a', kind: 'character', title: 'A', images: [] }, { id: 'world-b', kind: 'world', title: 'B', images: ['library/img/b.jpg', 'library/img/b2.jpg'] }];
  const r = packs.resolvePack({ id: 'p', look: 'doodle', library: ['character-a', 'gone-1', 'world-b'] }, lib);
  assert.deepEqual(r.library, ['character-a', 'world-b']); assert.equal(r.missing, 1);
  assert.deepEqual(r.libraryItems, [{ id: 'character-a', kind: 'character', title: 'A', image: null }, { id: 'world-b', kind: 'world', title: 'B', image: '/files/library/img/b.jpg' }]);
  assert.equal(r.cover, '/files/library/img/b.jpg'); assert.equal(r.lookLabel, LOOKS.doodle.label);
  const bare = packs.resolvePack({ id: 'p', look: 'doodle', library: [] }, lib);
  assert.equal(bare.cover, existsSync(path.join(STUDIO, 'app', 'ui', 'look-doodle.jpg')) ? '/ui/look-doodle.jpg' : null); assert.equal(bare.missing, 0);
  assert.equal(packs.resolvePack({ id: 'p', look: 'no-such-look', library: [] }, lib).cover, null);
});

test('CRUD round trip through the routes, in a temporary folder', async () => {
  const dir = fresh('crud');
  assert.equal((await call('GET', '/api/other')).handled, false);
  assert.deepEqual((await call('GET', '/api/packs')).body, []);
  assert.equal((await call('POST', '/api/packs', { look: 'noir' })).body.code, 'pack_title');

  const made = (await call('POST', '/api/packs', { title: 'Series A', look: 'noir', format: '9:16', duration: 75, languages: ['ru'], music: 'synthwave', notes: 'hook in 3 s', library: ['gone-card'], id: 'hack', builtin: true })).body;
  assert.match(made.id, /^pack-[a-z0-9]+$/); assert.equal(made.builtin, false); assert.equal(made.look, 'noir'); assert.equal(made.missing, 1); assert.deepEqual(made.library, []);
  assert.ok(made.lookLabel && made.createdAt);
  assert.deepEqual(readJson(path.join(dir, 'packs.json')).items[0].library, ['gone-card']);   // ids are kept on disk
  assert.equal(existsSync(path.join(dir, 'packs.json.tmp')), false);

  const upd = (await call('POST', `/api/packs/${made.id}`, { title: 'Series B', duration: 5, look: 'pixel', theme: null })).body;
  assert.deepEqual([upd.id, upd.title, upd.duration, upd.look, upd.theme, upd.music, upd.notes, upd.createdAt], [made.id, 'Series B', 15, 'pixel', LOOKS.pixel.theme, 'synthwave', 'hook in 3 s', made.createdAt]);
  assert.equal((await call('POST', `/api/packs/${made.id}`, { title: '' })).body.code, 'pack_title');
  assert.equal((await call('POST', `/api/packs/${made.id}`, { look: 'marker' })).body.theme, LOOKS.marker.theme);   // a new look brings its palette
  assert.equal((await call('POST', `/api/packs/${made.id}`, { look: 'motion-reel' })).body.theme, null);
  await call('POST', `/api/packs/${made.id}`, { look: 'pixel' });
  assert.equal((await call('GET', `/api/packs/${made.id}`)).body.title, 'Series B');

  const dup = (await call('POST', `/api/packs/${made.id}/duplicate`, {})).body;
  assert.notEqual(dup.id, made.id); assert.equal(dup.title, 'Series B (copy)'); assert.equal(dup.look, 'pixel');
  assert.equal((await call('POST', `/api/packs/${made.id}/duplicate`, { title: 'Копия' })).body.title, 'Копия');
  assert.equal((await call('GET', '/api/packs')).body.length, 3);

  assert.deepEqual((await call('POST', `/api/packs/${dup.id}/delete`)).body, { ok: true });
  assert.equal((await call('POST', `/api/packs/${dup.id}/delete`)).code, 404);
  assert.equal((await call('POST', '/api/packs/nope')).code, 404);
  assert.equal((await call('GET', '/api/packs/..%2F..%2Fx/export')).code, 404);
  assert.equal((await call('GET', '/api/packs')).body.length, 2);
  assert.equal(existsSync(path.join(STUDIO, 'packs', 'crud')), false);   // nothing leaked into the real folder
});

test('from-job builds a pack from a job brief', async () => {
  fresh('fromjob');
  mkdirSync(jobPath, { recursive: true });
  writeFileSync(path.join(jobPath, 'brief.json'), JSON.stringify({ topic: 'Сколько приносит кофемашина', languages: ['ru'], format: '9:16', duration: 50, theme: 'marker', look: 'marker', music: 'upbeat', arc: 'payoff',
    voices: { ru: 'voice-123' }, notes: 'Цифры только с источником', captions: true, castIdeas: 'рука с маркером', worldIdeas: 'лист', uiLang: 'ru', engine: 'cli', autoRender: true,
    libraryItems: [{ id: 'world-seed-marker-sheet', kind: 'world', title: 'Лист', images: [] }, { id: 'gone-x' }], references: [{ id: 'r1', title: 'Ref', tags: ['a'], prompt: 'do it' }] }));
  const r = await call('POST', '/api/packs/from-job', { jobId, title: 'Гаражная математика' });
  assert.equal(r.code, 200);
  const p = packs.getPack(r.body.id);
  assert.deepEqual([p.title, p.look, p.theme, p.format, p.duration, p.music, p.arc, p.captions], ['Гаражная математика', 'marker', 'marker', '9:16', 50, 'upbeat', 'payoff', true]);
  assert.deepEqual(p.languages, ['ru']); assert.deepEqual(p.voices, { ru: 'voice-123' });
  assert.deepEqual(p.library, ['world-seed-marker-sheet', 'gone-x']);
  assert.deepEqual([p.notes, p.castIdeas, p.worldIdeas], ['Цифры только с источником', 'рука с маркером', 'лист']);
  assert.equal(p.references.length, 1); assert.equal(p.references[0].prompt, 'do it');
  assert.match(p.description, /кофемашина/); assert.equal('topic' in p, false); assert.equal('engine' in p, false); assert.equal(p.builtin, false);
  assert.equal((await call('POST', '/api/packs/from-job', { jobId })).body.title, 'Сколько приносит кофемашина');   // title falls back to the topic
  assert.equal((await call('POST', '/api/packs/from-job', { jobId: '_no-such-job-xyz' })).code, 404);
  assert.equal((await call('POST', '/api/packs/from-job', { jobId: '../../etc' })).code, 404);
});

test('export → import round trip', async () => {
  fresh('io');
  const src = packs.createPack({ title: 'Экспорт', description: 'd', look: 'noir', format: '16:9', duration: 120, languages: ['ru', 'en'], music: 'synthwave', arc: 'payoff', captions: true, voices: { en: 'v1' },
    library: ['character-x'], castIdeas: 'c', worldIdeas: 'w', notes: 'n', references: [{ id: 'r', title: 'R', author: 'a', url: 'https://x', poster: '', tags: ['t'], prompt: 'p', keep: 'k' }] });
  const ex = await call('GET', `/api/packs/${src.id}/export`);
  assert.equal(ex.code, 200); assert.match(ex.headers['Content-Disposition'], /^attachment; filename="pack-[\w-]+\.json"$/);
  assert.equal(ex.body.kind, 'tvhead-pack'); assert.equal('id' in ex.body, false); assert.equal('createdAt' in ex.body, false);
  const imp = await call('POST', '/api/packs/import', { pack: ex.body });
  assert.equal(imp.code, 200); assert.notEqual(imp.body.id, src.id);
  const a = packs.getPack(src.id), b = packs.getPack(imp.body.id);
  for (const k of Object.keys(packs.normalizePack({}))) assert.deepEqual(b[k], a[k], k);
  assert.equal((await call('POST', '/api/packs/import', { pack: { pack: ex.body } })).code, 200);   // wrapped
  for (const junk of [null, 'text', [], {}, { look: 'noir' }]) assert.equal((await call('POST', '/api/packs/import', { pack: junk })).body.code, 'pack_bad_file');
  assert.equal(packs.listPacks([]).length, 3);
});

test('seeding happens once and matches real looks, music and library seed cards', () => {
  const dir = fresh('seed');
  const seed = JSON.parse(readFileSync(path.join(STUDIO, 'app', 'seed', 'packs.json'), 'utf8')), cards = new Set(readJson(path.join(STUDIO, 'app', 'seed', 'seed.json')).items.map(s => `${s.kind}-seed-${s.key}`));
  assert.ok(seed.items.length >= 5 && seed.items.length <= 6);
  for (const s of seed.items) {
    const n = packs.normalizePack(s);
    assert.ok(Object.hasOwn(LOOKS, s.look) || isMotionLook(s.look), `${s.key}: look ${s.look}`);
    assert.ok(Object.hasOwn(MUSIC_PRESETS, s.music) || ['auto', 'none'].includes(s.music), `${s.key}: music`);
    for (const k of ['title', 'description', 'look', 'format', 'duration', 'languages', 'music', 'arc', 'captions', 'library', 'notes', 'castIdeas', 'worldIdeas']) assert.deepEqual(n[k], s[k], `${s.key}.${k} survives validation`);
    for (const id of s.library) assert.ok(cards.has(id), `${s.key}: card ${id}`);
    assert.ok(existsSync(path.join(STUDIO, 'app', 'ui', `look-${s.look}.jpg`)), `${s.key}: look thumbnail`);
    assert.ok(s.notes.length > 200 && /[а-я]/i.test(s.notes));
  }
  assert.equal(packs.seedPacks(), seed.items.length);
  assert.ok(existsSync(path.join(dir, '.seeded-v1')));
  const all = packs.listPacks([]);
  assert.equal(all.length, seed.items.length); assert.ok(all.every(p => p.builtin && /^pack-seed-[\w-]+$/.test(p.id)));
  assert.equal(packs.seedPacks(), 0);
  assert.equal(packs.deletePack(all[0].id), true);   // a deleted built-in does not come back
  assert.equal(packs.seedPacks(), 0);
  assert.equal(packs.listPacks([]).length, seed.items.length - 1);
});

test('TVHEAD_PACKS_DIR moves the storage', () => {
  packs.setPacksDir(null);
  const old = process.env.TVHEAD_PACKS_DIR, d = path.join(tmp, 'env');
  process.env.TVHEAD_PACKS_DIR = d;
  try { assert.equal(packs.packsDir(), path.resolve(d)); packs.createPack({ title: 'env' }); assert.ok(existsSync(path.join(d, 'packs.json'))); }
  finally { if (old === undefined) delete process.env.TVHEAD_PACKS_DIR; else process.env.TVHEAD_PACKS_DIR = old; packs.setPacksDir(tmp); }
});
