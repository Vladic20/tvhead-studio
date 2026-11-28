// Honour HTTP(S)_PROXY / NO_PROXY for Node's fetch (corporate networks, sandboxes). Node's built-in fetch ignores them.
// On Windows, when no proxy variable is set, fall back to the system proxy (Internet Settings) if it is switched on and
// answers — the browser already goes through it, and OpenRouter is not reachable from every network. TVHEAD_PROXY=off disables this.
import { EnvHttpProxyAgent, setGlobalDispatcher } from 'undici';
import { spawnSync } from 'node:child_process';
import { connect } from 'node:net';

const env = process.env, has = () => env.HTTPS_PROXY || env.https_proxy || env.HTTP_PROXY || env.http_proxy;
const KEY = ['HKCU', 'Software', 'Microsoft', 'Windows', 'CurrentVersion', 'Internet Settings'].join(String.fromCharCode(92));
function systemProxy() {
  if (process.platform !== 'win32' || /^(off|0|false|no)$/i.test(env.TVHEAD_PROXY || '')) return null;
  const q = name => (spawnSync('reg', ['query', KEY, '/v', name], { encoding: 'utf8', windowsHide: true }).stdout || '').split(/\r?\n/).map(l => l.trim().split(/\s+/)).find(w => w[0] === name)?.slice(2).join(' ');
  if (!/^0x0*1$/i.test(q('ProxyEnable') || '')) return null;
  const s = q('ProxyServer') || '', one = s.includes('=') ? (s.split(';').find(x => /^https=/i.test(x)) || s.split(';').find(x => /^http=/i.test(x)) || '').split('=')[1] : s;
  const m = String(one || '').match(/^(?:https?:[/][/])?([a-z0-9.-]+):([0-9]+)$/i);
  return m ? { host: m[1], port: +m[2] } : null;
}
const alive = ({ host, port }) => new Promise(r => { const s = connect({ host, port, timeout: 400 }, () => { s.destroy(); r(true); }); s.on('error', () => r(false)); s.on('timeout', () => { s.destroy(); r(false); }); });

if (!has()) { const p = systemProxy(); if (p && await alive(p)) env.HTTPS_PROXY = env.HTTP_PROXY = `http://${p.host}:${p.port}`; }
if (has()) {
  if (!env.NO_PROXY && !env.no_proxy) env.NO_PROXY = 'localhost,127.0.0.1,::1';
  setGlobalDispatcher(new EnvHttpProxyAgent());
}
