// Clipper (3.0): runs Stream Clipper (a separate Python/FastAPI project) as a background sidecar and proxies its HTTP API.
// Routes: GET /api/clipper/status · POST /api/clipper/start | stop | config { dir } · /api/clipper/x/<api/…|media/…> → the sidecar.
// The clipper's code is never changed; the proxy only talks to 127.0.0.1 and only to the paths in PROXY_PREFIXES.
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync, mkdirSync, openSync, closeSync, statSync, readSync } from 'node:fs';
import { STUDIO } from './jobs.mjs';

export const PROXY_PREFIXES = ['api/', 'media/'];
const WIN = process.platform === 'win32';
const LOOPBACK = new Set(['127.0.0.1', 'localhost']);
const FORWARD = ['content-type', 'content-length', 'range', 'if-range', 'accept', 'if-none-match', 'if-modified-since', 'last-event-id'];
const HOP = new Set(['connection', 'keep-alive', 'transfer-encoding', 'upgrade', 'proxy-authenticate', 'proxy-authorization', 'te', 'trailer']);
const fail = (message, code) => Object.assign(new Error(message), { code });

// a folder is the clipper if it has app.py and sclip/ui/server.py
export function validDir(dir) {
  try { return !!dir && path.isAbsolute(dir) && statSync(path.join(dir, 'app.py')).isFile() && statSync(path.join(dir, 'sclip', 'ui', 'server.py')).isFile(); } catch { return false; }
}
// env → .clipper.json → the usual places
export function findClipper({ env = process.env, configFile = path.join(STUDIO, '.clipper.json'), home = os.homedir() } = {}) {
  let saved = null; try { saved = JSON.parse(readFileSync(configFile, 'utf8')).dir; } catch {}
  const list = [[env.TVHEAD_CLIPPER_DIR, 'env'], [saved, 'config'],
    ...['Desktop/Cliper', 'Cliper', 'stream-clipper', 'Desktop/stream-clipper'].map(d => [path.join(home, d), 'auto'])];
  for (const [dir, source] of list) if (dir && typeof dir === 'string' && validDir(path.resolve(dir))) return { dir: path.resolve(dir), source };
  return null;
}
// "<rest>" of /api/clipper/x/<rest> → "/<rest>" for the sidecar, or null when it is not on the allow-list
export function safeProxyPath(rest) {
  if (typeof rest !== 'string' || !rest || rest.length > 2000 || /[\\\s#?]|:\/\/|%(?:2f|5c|00)/i.test(rest) || rest.startsWith('/')) return null;
  if (!PROXY_PREFIXES.some(p => rest.startsWith(p))) return null;
  let parts; try { parts = rest.split('/').map(decodeURIComponent); } catch { return null; }
  if (parts.some((s, i) => s === '.' || s === '..' || /[\\/\0]/.test(s) || (!s && i < parts.length - 1))) return null;
  return '/' + rest;
}
const sameOrigin = req => { const o = req.headers.origin; if (!o) return true; try { return LOOPBACK.has(new URL(o).hostname); } catch { return false; } };

function ping(port, timeout = 2000) {   // GET /api/state answers 200 → a clipper lives on this port
  return new Promise(resolve => {
    const r = http.get({ host: '127.0.0.1', port, path: '/api/state', timeout }, res => { res.resume(); resolve(res.statusCode === 200); });
    r.on('timeout', () => r.destroy()); r.on('error', () => resolve(false));
  });
}
async function freePort(pref = 8765) {   // same search as the clipper's app.py: pref … pref+19, then any
  const tryPort = p => new Promise(resolve => { const s = net.createServer(); s.once('error', () => resolve(0)); s.listen(p, '127.0.0.1', () => { const got = s.address().port; s.close(() => resolve(got)); }); });
  for (let p = pref; p < pref + 20; p++) if (await tryPort(p)) return p;
  return tryPort(0);
}
function tail(file, bytes = 3000) {
  try {
    const size = statSync(file).size, n = Math.min(size, bytes), buf = Buffer.alloc(n), fd = openSync(file, 'r'); readSync(fd, buf, 0, n, size - n); closeSync(fd);
    return buf.toString('utf8').replace(/\r/g, '').split('\n').slice(n < size ? 1 : 0).join('\n').trim();
  } catch { return ''; }
}

export function createClipper({ studio = STUDIO, base = null, env = process.env, home = os.homedir() } = {}) {
  const configFile = path.join(studio, '.clipper.json'), logFile = path.join(studio, 'cache', 'clipper.log');
  let state = 'stopped', port = 0, child = null, owned = false, error = null, hint = null, starting = null, python = null, checked = 0;
  if (base) { const u = new URL(base); if (!LOOPBACK.has(u.hostname)) throw fail('The clipper must be on 127.0.0.1', 'clipper_not_local'); port = +u.port; state = 'running'; }

  const where = () => findClipper({ env, configFile, home });
  const lockPort = dir => { try { return +JSON.parse(readFileSync(path.join(dir, 'runs', '_app.json'), 'utf8')).port || 0; } catch { return 0; } };
  const pickPython = dir => [path.join(dir, '.venv', 'Scripts', 'python.exe'), path.join(dir, '.venv', 'bin', 'python')].find(f => existsSync(f)) || (WIN ? 'python' : 'python3');
  const version = dir => { try { return readFileSync(path.join(dir, 'VERSION'), 'utf8').trim().slice(0, 20); } catch { return null; } };
  const setError = (msg, why) => { state = 'error'; error = msg; hint = why || null; port = 0; owned = false; };
  function explain(log, dir) {   // the usual reasons the server does not come up
    const command = `cd "${dir}" && "${python}" -m pip install -r requirements.txt`;
    if (/No module named|ModuleNotFoundError|ImportError/.test(log)) return { code: 'requirements', command };
    if (/is not recognized|Python was not found|ENOENT/i.test(log)) return { code: 'python' };
    return { code: 'log', command };
  }
  function kill() {
    const c = child; child = null;
    if (!c || c.exitCode !== null) return;
    // a venv python.exe on Windows is a launcher with the real interpreter as its child: take the whole tree
    if (WIN) spawnSync('taskkill', ['/pid', String(c.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' }); else c.kill('SIGTERM');
  }

  async function status() {
    const found = base ? null : where();
    if (!base && !found) { if (!child) state = 'missing'; }
    else if (state === 'missing') state = 'stopped';
    if (!base && found && state === 'stopped' && Date.now() - checked > 3000) {   // the owner may have started the clipper himself
      checked = Date.now(); const p = lockPort(found.dir);
      if (p && await ping(p, 800) && state === 'stopped') { port = p; owned = false; state = 'running'; }
    }
    return { state, dir: found?.dir || null, source: found?.source || null, url: state === 'running' ? `http://127.0.0.1:${port}/` : null, version: found ? version(found.dir) : null,
      owned, error, hint, log: state === 'error' ? tail(logFile) : undefined };
  }

  function start() {
    if (base || state === 'running') return status();
    return starting ||= (async () => {
      const found = where();
      if (!found) { state = 'missing'; return; }
      const { dir } = found; error = hint = null; state = 'starting';
      const live = lockPort(dir);   // single instance: app.py keeps runs/_app.json { port, pid } while it lives
      if (live && await ping(live)) { port = live; owned = false; state = 'running'; return; }
      python = pickPython(dir); const want = await freePort(), t0 = Date.now();
      mkdirSync(path.dirname(logFile), { recursive: true });
      const fd = openSync(logFile, 'w');
      let exited = null, spawnErr = null;
      const c = spawn(python, ['app.py', '--no-browser', '--port', String(want)], { cwd: dir, windowsHide: true, stdio: ['ignore', fd, fd],
        env: { ...env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1', PYTHONUNBUFFERED: '1' } });
      closeSync(fd); child = c; owned = true;
      c.on('error', e => { spawnErr = e; });
      c.on('exit', code => { exited = code ?? -1; if (child === c) { child = null; if (state === 'running') { state = 'stopped'; port = 0; owned = false; } } });
      while (Date.now() - t0 < 60000 && exited === null && !spawnErr && child === c) {
        await new Promise(r => setTimeout(r, 400));
        const p = lockPort(dir);   // app.py moves to the next port when ours got taken meanwhile
        for (const cand of p && p !== want ? [want, p] : [want]) if (await ping(cand, 1000)) { if (child !== c) return; port = cand; state = 'running'; return; }
      }
      if (child !== c && exited === null && !spawnErr) return;   // stopped by the user while starting
      if (spawnErr) return setError(`Python: ${spawnErr.message}`, { code: 'python' });
      if (exited === 0) {   // app.py found a live instance by itself and left
        const p = lockPort(dir); if (p && await ping(p)) { port = p; owned = false; child = null; state = 'running'; return; }
      }
      const log = tail(logFile); kill();
      setError(exited === null ? 'The clipper did not answer in 60 seconds' : `The clipper stopped at once (exit ${exited})`, explain(log, dir));
    })().catch(e => setError(e.message, { code: 'log' })).finally(() => { starting = null; }).then(status);
  }
  function stop() {
    if (base) return;
    kill();
    if (state !== 'missing') state = 'stopped';
    port = 0; error = hint = null; owned = false; checked = Date.now();
  }

  function proxy(req, res, target) {
    const headers = { host: `127.0.0.1:${port}` };
    for (const k of FORWARD) if (req.headers[k]) headers[k] = req.headers[k];
    const up = http.request({ host: '127.0.0.1', port, method: req.method, path: target, headers }, r => {
      const out = {}; for (const [k, v] of Object.entries(r.headers)) if (!HOP.has(k)) out[k] = v;
      const sse = String(r.headers['content-type'] || '').includes('text/event-stream');
      if (sse) { out['cache-control'] = 'no-cache'; out['x-accel-buffering'] = 'no'; res.socket?.setNoDelay(true); }
      res.writeHead(r.statusCode, out); if (sse) res.flushHeaders();
      r.pipe(res);
    });
    up.on('error', e => {
      if (!base && e.code === 'ECONNREFUSED' && !starting) { state = 'stopped'; port = 0; owned = false; }
      if (res.headersSent) return res.destroy();
      res.writeHead(502, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' }); res.end(JSON.stringify({ error: 'The clipper does not answer', code: 'clipper_down' }));
    });
    res.on('close', () => up.destroy());   // the browser closed an EventSource or a video: drop the upstream too
    req.pipe(up);
  }

  async function route({ req, res, p, M, send, body }) {
    if (p !== '/api/clipper' && !p.startsWith('/api/clipper/')) return false;
    if (!sameOrigin(req)) return send(res, 403, { error: 'Foreign origin', code: 'clipper_origin' }), true;
    const X = '/api/clipper/x/';
    if (req.url.startsWith(X)) {   // the raw URL, not the normalised pathname: ".." must be seen and refused
      const raw = req.url.slice(X.length), q = raw.indexOf('?'), rest = q < 0 ? raw : raw.slice(0, q), query = q < 0 ? '' : raw.slice(q);
      const target = safeProxyPath(rest);
      if (!target || /[\s#\\]/.test(query)) return send(res, 400, { error: 'This path is not proxied', code: 'clipper_path' }), true;
      if (!['GET', 'HEAD', 'POST'].includes(M)) return send(res, 405, { error: 'Method not allowed', code: 'clipper_method' }), true;
      if (state !== 'running' || !port) return send(res, 503, { error: 'The clipper is not running', code: 'clipper_stopped' }), true;
      return proxy(req, res, target + query), true;
    }
    if (M === 'GET' && p === '/api/clipper/status') return send(res, 200, await status()), true;
    if (M === 'POST' && p === '/api/clipper/start') { start(); return send(res, 200, await status()), true; }   // answers at once: the UI polls status
    if (M === 'POST' && p === '/api/clipper/stop') { stop(); return send(res, 200, await status()), true; }
    if (M === 'POST' && p === '/api/clipper/config') {
      const given = String((await body()).dir || '').trim().replace(/^"|"$/g, '');
      if (!given || !path.isAbsolute(given) || !validDir(path.resolve(given))) throw fail('This folder is not Stream Clipper: it needs app.py and sclip/ui/server.py', 'clipper_dir');
      const dir = path.resolve(given);
      if (where()?.dir !== dir) stop();
      writeFileSync(configFile, JSON.stringify({ dir }, null, 2));
      if (where()?.dir !== dir) throw fail('TVHEAD_CLIPPER_DIR points to another folder and wins over the saved one', 'clipper_env');
      return send(res, 200, await status()), true;
    }
    return send(res, 404, { error: 'not found', code: 'clipper_route' }), true;
  }
  return { route, status, start, stop, dispose: () => { if (owned) kill(); }, get port() { return port; } };
}

let main = null;
export const route = ctx => ctx.p === '/api/clipper' || ctx.p.startsWith('/api/clipper/') ? (main ||= createClipper()).route(ctx) : false;
export function dispose() { main?.dispose(); }
