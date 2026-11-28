// Clipper feature: folder detection, the proxy allow-list and proxying against a fake sidecar (no Python, no network).
import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { mkdirSync, writeFileSync, rmSync, mkdtempSync } from 'node:fs';
import { validDir, findClipper, safeProxyPath, createClipper } from '../app/clipper.mjs';

const TMP = mkdtempSync(path.join(os.tmpdir(), 'tvh-clipper-'));
test.after(() => rmSync(TMP, { recursive: true, force: true }));
const fakeClipper = dir => { mkdirSync(path.join(dir, 'sclip', 'ui'), { recursive: true }); writeFileSync(path.join(dir, 'app.py'), ''); writeFileSync(path.join(dir, 'sclip', 'ui', 'server.py'), ''); return dir; };
const listen = srv => new Promise(r => srv.listen(0, '127.0.0.1', () => r(srv.address().port)));
const send = (res, code, body) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(body)); };
// a studio-like server around one clipper instance (same ctx as app/server.mjs builds)
async function studio(clipper) {
  const srv = http.createServer(async (req, res) => {
    const url = new URL(req.url, 'http://x');
    const body = () => new Promise((ok, bad) => { const c = []; req.on('data', d => c.push(d)); req.on('end', () => { try { ok(c.length ? JSON.parse(Buffer.concat(c)) : {}); } catch (e) { bad(e); } }); });
    try { if (!await clipper.route({ req, res, url, p: url.pathname, M: req.method, send, body })) send(res, 404, { error: 'unrouted' }); }
    catch (e) { send(res, e.code ? 400 : 500, { error: e.message, code: e.code }); }
  });
  return { srv, base: `http://127.0.0.1:${await listen(srv)}` };
}

test('validDir wants app.py and sclip/ui/server.py', () => {
  const good = fakeClipper(path.join(TMP, 'good')), half = path.join(TMP, 'half');
  mkdirSync(half, { recursive: true }); writeFileSync(path.join(half, 'app.py'), '');
  assert.equal(validDir(good), true);
  assert.equal(validDir(half), false);
  assert.equal(validDir(path.join(TMP, 'nope')), false);
  assert.equal(validDir('relative/dir'), false);
  assert.equal(validDir(''), false);
});

test('findClipper: env, then .clipper.json, then the usual places', () => {
  const home = path.join(TMP, 'home'), auto = fakeClipper(path.join(home, 'Desktop', 'Cliper')), saved = fakeClipper(path.join(TMP, 'saved')), fromEnv = fakeClipper(path.join(TMP, 'env'));
  const configFile = path.join(TMP, '.clipper.json'), none = path.join(TMP, 'none.json');
  assert.deepEqual(findClipper({ env: {}, configFile: none, home }), { dir: auto, source: 'auto' });
  writeFileSync(configFile, JSON.stringify({ dir: saved }));
  assert.deepEqual(findClipper({ env: {}, configFile, home }), { dir: saved, source: 'config' });
  assert.deepEqual(findClipper({ env: { TVHEAD_CLIPPER_DIR: fromEnv }, configFile, home }), { dir: fromEnv, source: 'env' });
  assert.equal(findClipper({ env: { TVHEAD_CLIPPER_DIR: path.join(TMP, 'gone') }, configFile, home }).source, 'config');   // a broken env falls through
  writeFileSync(configFile, 'not json');
  assert.equal(findClipper({ env: {}, configFile, home }).source, 'auto');
  assert.equal(findClipper({ env: {}, configFile: none, home: path.join(TMP, 'empty-home') }), null);
});

test('safeProxyPath: only api/ and media/, nothing that climbs or leaves', () => {
  for (const ok of ['api/state', 'api/jobs/j1_170/events', 'api/runs/twitch_123/clips/4/decision', 'media/twitch_123/clips/01_x.mp4', 'media/r/clips/%D0%BA%D0%BB%D0%B8%D0%BF.mp4'])
    assert.equal(safeProxyPath(ok), '/' + ok, ok);
  for (const bad of ['', 'state', 'theme.css', 'fonts/a.ttf', 'apix/state', '/api/state', '//evil.test/api/', 'http://evil.test/api/state', 'api/http://evil.test', 'api/../secrets.yaml', 'api/..', 'media/r/../../config.toml',
    'api/%2e%2e/x', 'media/r/%2E%2E/x', 'api/a%2f..%2fb', 'api/a%5cb', 'api\state', 'api/./state', 'api//state', 'api/a b', 'api/x?y', 'api/x#y', 'api/%zz', 'api/%00', 'API/state', null, 42])
    assert.equal(safeProxyPath(bad), null, String(bad));
});

test('proxy: JSON POST, incremental SSE, Range → 206, errors pass through', async t => {
  const seen = [], mp4 = Buffer.from(Array.from({ length: 1000 }, (_, i) => i % 251));
  const sidecar = http.createServer((req, res) => {
    seen.push({ method: req.method, url: req.url, host: req.headers.host, origin: req.headers.origin, cookie: req.headers.cookie });
    if (req.method === 'POST' && req.url === '/api/runs/r1/clips/2/decision') {
      const c = []; req.on('data', d => c.push(d));
      return req.on('end', () => send(res, 200, { ok: true, got: JSON.parse(Buffer.concat(c)), type: req.headers['content-type'] }));
    }
    if (req.url === '/api/jobs/j1/events') {
      res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache' });
      res.write('data: {"stage":"audio","pct":10}\n\n');
      return setTimeout(() => res.end('data: {"stage":"done","pct":100,"final":true}\n\n'), 500);
    }
    if (req.url.startsWith('/media/r1/clips/a.mp4')) {
      const m = /bytes=(\d+)-(\d*)/.exec(req.headers.range || '');
      if (!m) { res.writeHead(200, { 'Content-Type': 'video/mp4', 'Content-Length': mp4.length, 'Accept-Ranges': 'bytes' }); return res.end(mp4); }
      const a = +m[1], b = m[2] ? +m[2] : mp4.length - 1;
      res.writeHead(206, { 'Content-Type': 'video/mp4', 'Content-Range': `bytes ${a}-${b}/${mp4.length}`, 'Content-Length': b - a + 1, 'Accept-Ranges': 'bytes' });
      return res.end(mp4.subarray(a, b + 1));
    }
    if (req.url === '/api/state?x=1') return send(res, 200, { runs: [] });
    send(res, 404, { detail: 'прогон не найден' });
  });
  const port = await listen(sidecar), { srv, base } = await studio(createClipper({ studio: TMP, base: `http://127.0.0.1:${port}` }));
  t.after(() => { srv.closeAllConnections(); srv.close(); sidecar.closeAllConnections(); sidecar.close(); });
  const X = base + '/api/clipper/x/';

  assert.equal((await (await fetch(base + '/api/clipper/status')).json()).state, 'running');

  let r = await fetch(X + 'api/runs/r1/clips/2/decision', { method: 'POST', headers: { 'Content-Type': 'application/json', Origin: base, Cookie: 'a=b' }, body: JSON.stringify({ decision: 'approve' }) });
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), { ok: true, got: { decision: 'approve' }, type: 'application/json' });
  assert.deepEqual(seen.at(-1), { method: 'POST', url: '/api/runs/r1/clips/2/decision', host: `127.0.0.1:${port}`, origin: undefined, cookie: undefined });   // the sidecar sees its own Host, no Origin, no cookies

  r = await fetch(X + 'api/state?x=1'); assert.deepEqual(await r.json(), { runs: [] });   // the query travels
  r = await fetch(X + 'api/runs/nope'); assert.equal(r.status, 404); assert.deepEqual(await r.json(), { detail: 'прогон не найден' });

  const t0 = Date.now(); r = await fetch(X + 'api/jobs/j1/events');
  assert.match(r.headers.get('content-type'), /text\/event-stream/);
  const reader = r.body.getReader(), dec = new TextDecoder();
  const first = dec.decode((await reader.read()).value), firstAt = Date.now() - t0;
  assert.match(first, /"stage":"audio"/); assert.doesNotMatch(first, /"final"/);
  assert.ok(firstAt < 400, `the first event must not wait for the stream end (${firstAt} ms)`);
  let rest = ''; for (;;) { const { value, done } = await reader.read(); if (done) break; rest += dec.decode(value); }
  assert.match(rest, /"final":true/); assert.ok(Date.now() - t0 >= 450);

  r = await fetch(X + 'media/r1/clips/a.mp4?v=5', { headers: { Range: 'bytes=100-199' } });
  assert.equal(r.status, 206); assert.equal(r.headers.get('content-range'), 'bytes 100-199/1000'); assert.equal(r.headers.get('content-length'), '100');
  assert.deepEqual(Buffer.from(await r.arrayBuffer()), mp4.subarray(100, 200));
  r = await fetch(X + 'media/r1/clips/a.mp4'); assert.equal(r.status, 200); assert.equal((await r.arrayBuffer()).byteLength, 1000
);

  const before = seen.length;   // refused before anything reaches the sidecar
  const raw = p => new Promise(ok => http.get({ host: '127.0.0.1', port: new URL(base).port, path: p }, res => { res.resume(); ok(res.statusCode); }));
  for (const p of ['/api/clipper/x/api/../../secrets.yaml', '/api/clipper/x/theme.css', '/api/clipper/x/http://evil.test/api/state', '/api/clipper/x//evil.test/api/x', '/api/clipper/x/media/r1/%2e%2e/%2e%2e/config.toml', '/api/clipper/x/']) assert.equal(await raw(p), 400, p);
  assert.equal((await fetch(X + 'api/state', { method: 'DELETE' })).status, 405);
  assert.equal((await fetch(X + 'api/keys', { method: 'POST', headers: { 'Content-Type': 'application/json', Origin: 'https://evil.test' }, body: '{}' })).status, 403);
  assert.equal(seen.length, before);
});

test('proxy answers 503 while stopped and 502 when the sidecar is gone; config refuses a wrong folder', async t => {
  const home = path.join(TMP, 'home2'); mkdirSync(home, { recursive: true });
  const stopped = createClipper({ studio: path.join(TMP, 'studio2'), env: {}, home }), a = await studio(stopped);
  const dead = http.createServer(); const port = await listen(dead); await new Promise(r => dead.close(r));
  const b = await studio(createClipper({ studio: TMP, base: `http://127.0.0.1:${port}` }));
  t.after(() => { a.srv.close(); b.srv.close(); });
  assert.equal((await (await fetch(a.base + '/api/clipper/status')).json()).state, 'missing');
  let r = await fetch(a.base + '/api/clipper/x/api/state'); assert.equal(r.status, 503); assert.equal((await r.json()).code, 'clipper_stopped');
  r = await fetch(a.base + '/api/clipper/start', { method: 'POST' }); assert.equal((await r.json()).state, 'missing');
  r = await fetch(a.base + '/api/clipper/config', { method: 'POST', body: JSON.stringify({ dir: path.join(TMP, 'half') }) }); assert.equal(r.status, 400); assert.equal((await r.json()).code, 'clipper_dir');
  r = await fetch(a.base + '/api/clipper/config', { method: 'POST', body: JSON.stringify({ dir: 'Cliper' }) }); assert.equal(r.status, 400);
  r = await fetch(b.base + '/api/clipper/x/api/state'); assert.equal(r.status, 502); assert.equal((await r.json()).code, 'clipper_down');
  r = await fetch(a.base + '/api/other'); assert.equal(r.status, 404); assert.equal((await r.json()).error, 'unrouted');
  assert.throws(() => createClipper({ base: 'http://example.com:80' }), /127\.0\.0\.1/);
});

test('ui: every clipper.* key exists in both languages', async () => {
  const { readFileSync } = await import('node:fs');
  const src = readFileSync(new URL('../app/ui/clipper.js', import.meta.url), 'utf8'), I18N = { ru: {}, en: {} };
  new Function('I18N', '$', 'LS', 'TVH', 'document', src)(I18N, () => null, { get: (k, d) => d }, {}, {});   // only the dictionaries run: the view returns early without its <main>
  assert.deepEqual(Object.keys(I18N.ru).sort(), Object.keys(I18N.en).sort());
  for (const k of Object.keys(I18N.en)) { assert.match(k, /^clipper\./); assert.ok(I18N.ru[k].trim() && I18N.en[k].trim(), k); }
  const used = new Set([...src.matchAll(/'(clipper\.[\w.]*\w)'(?!:)/g)].map(m => m[1]).filter(k => !['clipper.run', 'clipper.form'].includes(k)));   // every literal that is not a dictionary entry or a localStorage key
  // keys built at run time: t('clipper.stage.' + s) and the like
  const families = { 'clipper.st.': ['missing', 'stopped', 'starting', 'running', 'error'], 'clipper.err.': ['python', 'requirements', 'log'], 'clipper.profile.': ['auto', 'stream', 'esports'],
    'clipper.stage.': ['queued', 'source', 'audio', 'chat', 'scoring', 'transcribe', 'judge_a', 'judge_b', 'render', 'done', 'error'], 'clipper.job.': ['run', 'render', 'rerender', 'layout'],
    'clipper.t.': ['download', 'loudness', 'chat', 'transcribe', 'judge', 'render'], 'clipper.cat.': ['funny', 'fail', 'clutch', 'rage', 'shock', 'wholesome', 'bug', 'hype', 'other', 'break'] };
  for (const [p, list] of Object.entries(families)) { assert.ok(src.includes(`'${p}'`), `prefix ${p} is used`); for (const s of list) used.add(p + s); }
  assert.ok(used.size > 100, `found ${used.size} keys`);
  const missing = [...used].filter(k => !(k in I18N.ru) || !(k in I18N.en)), unused = Object.keys(I18N.en).filter(k => !used.has(k));
  assert.deepEqual(missing, [], 'used but not translated'); assert.deepEqual(unused, [], 'translated but never used');
});
