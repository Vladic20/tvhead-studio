// References (3.0): a local gallery of motion-graphics references synced from https://prompt-motion.com (TVHEAD_REFS_URL), a reference gallery only.
// We keep metadata in cache/refs/ (catalog.json, items/<slug>.json, small posters/), stream previews from their CDN, always show the author and
// link to the original page. Their robots.txt allows `/` (Content-Signal: use=reference) and disallows /api/: we never call /api/, identify honestly,
// fetch at most 3 pages at a time with a delay, send conditional requests and only re-read items that changed.
//   index:   /llms.txt (their own machine-readable list: title, page, author, kind, in popularity order) + /sitemap.xml (lastmod)
//   cards:   /tags/<id> pages (RSC payload: tags, poster, preview, video, dates), items the tag pages miss come from the item page
//   details: item pages (JSON-LD VideoObject + RSC: prompt or skill text), on demand and in a slow background queue, cached by slug + lastmod
// Every parser is defensive: when the site changes shape the sync fails soft (old cache stays, the error goes to the status), the server never crashes.
import '../lib/net.mjs';
import https from 'node:https';
import { createHash } from 'node:crypto';
import { Agent } from 'undici';
import path from 'node:path';
import { existsSync, mkdirSync, readdirSync, writeFileSync, renameSync } from 'node:fs';
import { STUDIO, readJson, writeJson } from './jobs.mjs';

export const UA = 'tvhead-studio/3.0 (local reference gallery)';
export const SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,80}$/i;
const DEFAULT_BASE = 'https://prompt-motion.com';
const STATIC = new Set(['about', 'api', 'blog', 'confirm', 'customize', 'jobs', 'pro', 'sponsor', 'stats', 'tags', 'templates', 'unsubscribe', 'waitlist', 'llms', 'sitemap', 'robots']);
const FRESH = 30 * 60e3, EVERY = 6 * 3600e3, DAY = 86400e3, IDLE = 6000, SEG = 12000, BIG = 256 * 1024;
const PROXIED = !!(process.env.HTTPS_PROXY || process.env.https_proxy || process.env.HTTP_PROXY || process.env.http_proxy);
let fresh = null;   // no keep-alive: on a network that cuts long transfers every request needs its own connection
const oneShot = () => fresh ||= new Agent({ keepAliveTimeout: 1, keepAliveMaxTimeout: 1, pipelining: 0 });
const NOTES = { not_public: 'The author did not share the prompt for this video.', unavailable: 'Could not load the page with the prompt right now.', unparsed: 'The page layout is not recognised: open the original page.' };

export const validSlug = s => typeof s === 'string' && SLUG_RE.test(s) && !STATIC.has(s.toLowerCase());
const err = (message, code, extra) => Object.assign(new Error(message), { code, refs: true, ...extra });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const clip = (v, n) => String(v ?? '').replace(/\u0000/g, '').slice(0, n);
const str = v => { try { const s = JSON.parse(v); return typeof s === 'string' ? s : null; } catch { return null; } };
const STR = '"(?:[^"\\\\]|\\\\.)*"';   // a JSON string literal
const unent = s => String(s).replace(/&(amp|lt|gt|quot|#39|#x27);/g, (_, e) => ({ amp: '&', lt: '<', gt: '>', quot: '"', '#39': "'", '#x27': "'" }[e]));
const pretty = id => { const s = String(id).replace(/-/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1); };
const isDate = s => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}/.test(s);
const tagIds = a => (Array.isArray(a) ? a : []).filter(x => typeof x === 'string' && /^[a-z0-9][a-z0-9-]{0,39}$/.test(x)).slice(0, 12);

// site origin and its media host: the only two hosts this module ever talks to
export function hostsOf(base = DEFAULT_BASE, media) {
  let u; try { u = new URL(base); } catch { u = new URL(DEFAULT_BASE); }
  if (!/^https?:$/.test(u.protocol)) u = new URL(DEFAULT_BASE);
  return { origin: u.origin, host: u.host, media: media || `media.${u.host}` };
}
// a media URL is kept only when it is https on the media host
export function mediaUrl(u, H = hostsOf()) {
  try { const x = new URL(String(u)); return x.protocol === 'https:' && x.host === H.media && x.href.length < 400 ? x.href : ''; } catch { return ''; }
}
function slugOfUrl(u, H) {
  try { const x = new URL(u, H.origin); if (x.host !== H.host) return null; const seg = x.pathname.split('/').filter(Boolean); return seg.length === 1 && validSlug(seg[0]) ? seg[0] : null; } catch { return null; }
}

// ─── parsers (pure, exported for tests) ──────────────────────────────────────────────────────
export function parseSitemap(xml, H = hostsOf()) {
  const items = [], tags = [], seen = new Set();
  for (const m of String(xml || '').matchAll(/<url>([\s\S]*?)<\/url>/g)) {
    const loc = unent((m[1].match(/<loc>\s*([^<\s]+)\s*<\/loc>/) || [])[1] || ''), lastmod = (m[1].match(/<lastmod>\s*([^<\s]+)\s*<\/lastmod>/) || [])[1];
    const slug = slugOfUrl(loc, H);
    if (slug && !seen.has(slug)) { seen.add(slug); items.push({ slug, lastmod: isDate(lastmod) ? lastmod.slice(0, 10) : '' }); continue; }
    const tm = loc.match(/\/tags\/([a-z0-9][a-z0-9-]{0,39})\/?$/); if (tm && loc.startsWith(H.origin + '/')) tags.push(tm[1]);
  }
  return { items, tags: [...new Set(tags)] };
}
// llms.txt: "- [Title](https://site/slug): by @author, prompt" in popularity order; "- [Long label](https://site/tags/id): …" for topics
export function parseLlms(txt, H = hostsOf()) {
  const items = [], tags = [], seen = new Set();
  for (const line of String(txt || '').split(/\r?\n/)) {
    const m = line.match(/^\s*[-*]\s*\[([^\]]{1,300})\]\((https?:\/\/[^)\s]+)\)\s*:?\s*(.*)$/); if (!m) continue;
    const slug = slugOfUrl(m[2], H), by = m[3].match(/by\s+@([\w.-]{1,60})/i);
    if (slug && by && !seen.has(slug)) { seen.add(slug); items.push({ slug, title: clip(m[1].trim(), 200), author: by[1], kind: /\bskill\b/i.test(m[3].replace(by[0], '')) ? 'skill' : 'prompt', rank: items.length + 1 }); continue; }
    const tm = m[2].match(/\/tags\/([a-z0-9][a-z0-9-]{0,39})\/?$/); if (tm && m[2].startsWith(H.origin + '/')) tags.push(tm[1]);
  }
  return { items, tags: [...new Set(tags)] };
}
// the React flight text of a page: either the body itself (RSC: 1) or the __next_f chunks of the HTML
export function flightOf(body) {
  body = String(body || ''); if (!body.includes('__next_f')) return body;
  let out = ''; for (const m of body.matchAll(new RegExp(`self\\.__next_f\\.push\\(\\[1,(${STR})\\]\\)`, 'g'))) out += str(m[1]) || '';
  return out;
}
// gallery cards inside a list page; also works on a body that was cut off mid-way
export function parseCards(body, H = hostsOf()) {
  const cards = [], seen = new Set();
  for (const m of flightOf(body).matchAll(/\{"slug":"[^"]{1,90}"[^{}]{0,4000}\}/g)) {
    let c; try { c = JSON.parse(m[0]); } catch { continue; }
    if (!validSlug(c.slug) || seen.has(c.slug) || !(c.poster || c.video || c.handle)) continue; seen.add(c.slug);
    cards.push({ slug: c.slug, title: clip(c.title, 200), author: clip(c.handle, 80).replace(/^@/, ''), kind: Array.isArray(c.tags) && c.tags.includes('skill') ? 'skill' : 'prompt', tags: tagIds(c.contentTags),
      poster: mediaUrl(c.poster, H), preview: mediaUrl(c.preview, H), video: mediaUrl(c.video, H), width: +c.width || 0, height: +c.height || 0,
      date: isDate(c.date) ? c.date.slice(0, 10) : '', publishedAt: isDate(c.publishedAt) ? c.publishedAt.slice(0, 10) : '', shared: c.promptShared !== false });
  }
  return cards;
}
export function parseTagLabels(body) {
  const out = {};
  for (const m of flightOf(body).matchAll(new RegExp(`"href":"/tags/([a-z0-9][a-z0-9-]{0,39})"[^{}]{0,400}?"children":(${STR})`, 'g'))) { const l = str(m[2]); if (l && l.length < 40) out[m[1]] ||= l; }
  return out;
}
const meta = (html, name) => { const m = html.match(new RegExp(`<meta[^>]+(?:property|name)="${name}"[^>]+content="([^"]*)"`)); return m ? unent(m[1]) : ''; };
function flightText(flight, ref) {   // "$2f" → the text row `2f:T<hex bytes>,<text>`
  const m = flight.match(new RegExp(`(?:^|\\n)${ref}:T([0-9a-f]+),`)); if (!m) return null;
  return Buffer.from(flight.slice(m.index + m[0].length, m.index + m[0].length + parseInt(m[1], 16))).subarray(0, parseInt(m[1], 16)).toString('utf8');
}
// an item page → everything we show about one reference, or null when the page is not an item
export function parseItemPage(html, slug, H = hostsOf()) {
  html = String(html || ''); let ld = null;
  for (const m of html.matchAll(/<script[^>]+type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/g)) {
    try { const j = JSON.parse(m[1]); const v = [].concat(j['@graph'] || j).find(x => x && x['@type'] === 'VideoObject'); if (v) { ld = v; break; } } catch {}
  }
  const flight = flightOf(html), poster = mediaUrl([].concat(ld?.thumbnailUrl || [])[0] || meta(html, 'og:image'), H);
  const video = mediaUrl(ld?.contentUrl || (flight.match(/"src":"(https:[^"]+\.mp4)"/) || [])[1], H);
  if (!ld && !poster && !video) return null;
  const desc = clip(ld?.description || meta(html, 'og:description'), 600);
  const handle = (String(ld?.creator?.url || '').match(/(?:x|twitter)\.com\/([\w.-]{1,60})\/?$/) || [])[1] || (desc.match(/by @([\w.-]{1,60})/) || [])[1] || (flight.match(/"entry-creator"[\s\S]{0,3000}?"children":\["@","([\w.-]{1,60})"\]/) || [])[1] || '';
  let tags = [];
  for (const m of flight.matchAll(/"tags":(\[(?:"[a-z0-9-]+",?)*\])/g)) { try { tags = tagIds(JSON.parse(m[1])).filter(x => x !== 'prompt' && x !== 'skill'); } catch {} if (tags.length) break; }
  const skillAt = flight.search(/"children":"Skill"\}\]/), promptM = flight.match(new RegExp(`"prompt":(${STR})`));
  let kind = skillAt >= 0 && !promptM ? 'skill' : promptM ? 'prompt' : /\bskill\b/i.test(desc) && !/\bprompt\b/i.test(desc) ? 'skill' : 'prompt', prompt = null;
  if (promptM) { const v = str(promptM[1]); prompt = !v || v === '$undefined' ? null : /^\$[0-9a-f]+$/.test(v) ? flightText(flight, v.slice(1)) : v.replace(/^\$\$/, '$'); }
  else if (skillAt >= 0) {   // a skill: its description, the install command and the repository
    const sec = flight.slice(skillAt, skillAt + 6000);
    const about = str((sec.match(new RegExp(`\\["\\$","p",null,\\{[^{}]*?"children":(${STR})`)) || [])[1]), cmd = str((sec.match(new RegExp(`"text":(${STR})`)) || [])[1]);
    const repo = (sec.match(/"href":"(https:\/\/[^"]{1,300})"[^\]]{0,300}?"children":\["View repo"/) || flight.match(/"href":"(https:\/\/[^"]{1,300})"[^\]]{0,300}?"children":\["View repo"/) || [])[1];
    prompt = [about, cmd, repo].filter(Boolean).join('\n\n') || null;
  }
  return { slug, title: clip(ld?.name || meta(html, 'og:title'), 200), author: handle, authorName: clip(ld?.creator?.name, 80), kind, tags, poster, video,
    width: +ld?.width || 0, height: +ld?.height || 0, date: isDate(ld?.uploadDate) ? ld.uploadDate.slice(0, 10) : '', description: desc,
    post: (flight.match(/"href":"(https:\/\/(?:x|twitter)\.com\/[\w.-]+\/status\/\d+)"/) || [])[1] || '',
    model: clip((flight.match(/"children":"Model"\}\],\["\$","dd",null,\{[^{}]*?"children":"([^"]{1,60})"/) || [])[1], 60),
    prompt: prompt ? clip(prompt, 20000) : null, promptNote: prompt ? null : 'not_public' };
}

// ─── catalog queries (pure) ──────────────────────────────────────────────────────────────────
export const isNewItem = (it, cat, now = Date.now()) => !!(it.firstSeen && cat.newSince && it.firstSeen >= cat.newSince && Date.parse(it.firstSeen) > now - 30 * DAY);
export function publicItem(it, cat, now) {
  return { id: it.slug, slug: it.slug, url: it.url, author: it.author || '', title: it.title || '', kind: it.kind || 'prompt', tags: it.tags || [], poster: it.poster || '', video: it.video || '', preview: it.preview || '',
    width: it.width || 0, height: it.height || 0, date: it.date || '', publishedAt: it.publishedAt || '', firstSeen: it.firstSeen || '', isNew: isNewItem(it, cat, now), rank: it.rank || null, hasPrompt: it.hasPrompt ?? null };
}
export function queryCatalog(cat, query = {}, { now = Date.now(), prompts } = {}) {
  const all = cat?.items || [], labels = cat?.labels || {}, counts = {};
  for (const it of all) for (const g of it.tags || []) counts[g] = (counts[g] || 0) + 1;
  const order = [...new Set([...(cat?.tags || []), ...Object.keys(counts)])];
  const q = clip(query.q, 120).trim().toLowerCase().split(/\s+/).filter(Boolean), tag = clip(query.tag, 40), kind = ['prompt', 'skill'].includes(query.kind) ? query.kind : '';
  let list = all.filter(it => (!tag || (it.tags || []).includes(tag)) && (!kind || it.kind === kind)
    && (!q.length || q.every(w => `${it.title} @${it.author} ${it.authorName || ''} ${(it.tags || []).join(' ')} ${it.kind} ${prompts?.get(it.slug) || ''}`.toLowerCase().includes(w))));
  const rank = it => it.rank || 1e9, day = it => it.publishedAt || (it.firstSeen || '').slice(0, 10) || it.date || '';
  list = [...list].sort(query.sort === 'new' ? (a, b) => day(b).localeCompare(day(a)) || (b.date || '').localeCompare(a.date || '') || rank(a) - rank(b) : (a, b) => rank(a) - rank(b) || day(b).localeCompare(day(a)));
  const offset = Math.max(0, parseInt(query.offset) || 0), limit = query.limit === undefined || query.limit === null || query.limit === '' ? 500 : Math.min(1000, Math.max(0, parseInt(query.limit) || 0));
  const since = isDate(query.since) ? query.since : null;
  return { total: list.length, all: all.length, newCount: all.filter(it => since ? (it.firstSeen || '') > since : isNewItem(it, cat, now)).length,
    categories: order.filter(id => counts[id]).map(id => ({ id, label: labels[id] || pretty(id), count: counts[id] })), items: list.slice(offset, offset + limit).map(it => publicItem(it, cat, now)) };
}

// ─── the store: cache, polite fetching, sync, details, media proxy ───────────────────────────
export function createRefs(opts = {}) {
  const H = hostsOf(opts.base || process.env.TVHEAD_REFS_URL, opts.media || process.env.TVHEAD_REFS_MEDIA);
  const dir = opts.dir || path.join(STUDIO, 'cache', 'refs'), fetchFn = opts.fetch || ((...a) => fetch(...a)), now = opts.now || (() => Date.now());
  const delay = opts.delay ?? 300, detailDelay = opts.detailDelay ?? 1200, log = opts.log || (() => {});
  const allowProxy = opts.proxy ?? /^(on|1|true|yes)$/i.test(process.env.TVHEAD_REFS_PROXY || '');
  const file = (...p) => path.join(dir, ...p), iso = () => new Date(now()).toISOString();
  let cat = null, syncing = null, details = null, job = null, queue = null, timer = null, stopped = false, budget = 0, active = 0, gate = Promise.resolve(), net = null, sawCut = false, prompts = null, streams = 0;
  const waiters = [], inflight = new Map();

  const catalog = () => cat ||= { syncedAt: null, source: H.origin, items: [], error: null, etags: {}, labels: {}, tags: [], newSince: null, listsAt: null, net: 'ok', ...(readJson(file('catalog.json')) || {}) };
  const save = () => { try { mkdirSync(dir, { recursive: true }); writeJson(file('catalog.json'), catalog()); } catch (e) { log('refs: cannot write the cache: ' + e.message); } };
  const find = slug => catalog().items.find(it => it.slug === slug);
  const netMode = () => net || catalog().net || 'ok';

  // one polite GET to the site: ≤ 3 at a time, a gap between starts, a request budget per sync, a body that stalls is returned as partial
  async function get(url, { etag, rsc } = {}) {
    const u = new URL(url); if (u.origin !== H.origin) throw err('refused: not the reference site', 'host');
    if (budget-- <= 0) throw err('the request budget of this sync is used up', 'budget');
    while (active >= 3) await new Promise(r => waiters.push(r));
    active++; const wait = gate; gate = wait.then(() => sleep(delay)); await wait;
    const ac = new AbortController(), hard = setTimeout(() => ac.abort(), 30000); let idle, text = '', status = 0;
    try {
      const r = await fetchFn(url, { headers: { 'User-Agent': UA, Accept: rsc ? 'text/x-component' : 'text/html,application/xml,text/plain;q=0.9,*/*;q=0.5', ...(etag ? { 'If-None-Match': etag } : {}), ...(rsc ? { RSC: '1' } : {}) }, signal: ac.signal, ...(netMode() === 'limited' && !opts.fetch && !PROXIED ? { dispatcher: oneShot() } : {}) });
      status = r.status; if (status === 304) return { status, text: '', etag };
      if (r.url && new URL(r.url).origin !== H.origin) throw err('refused: redirected to another host', 'host');
      if (!r.ok) throw err(`${u.pathname}: HTTP ${status}`, 'http');
      const rd = r.body?.getReader?.(), dec = new TextDecoder();
      if (!rd) text = await r.text();
      else for (;;) { idle = setTimeout(() => ac.abort(), IDLE); const { done, value } = await rd.read(); clearTimeout(idle); if (done) break; text += dec.decode(value, { stream: true }); if (text.length > 4e6) throw err(`${u.pathname}: too large`, 'http'); }
      return { status, text, etag: r.headers.get('etag') || null };
    } catch (e) {
      if (status === 200 && text.length > 2000 && !e.refs) { net = 'limited'; sawCut = true; return { status, text, etag: null, partial: true }; }   // the connection was cut mid-way: use what arrived
      throw e.refs ? e : err(`${u.pathname}: ${e.name === 'AbortError' || e.name === 'TimeoutError' ? 'timed out' : e.cause?.code || e.message}`, 'offline');
    } finally { clearTimeout(hard); clearTimeout(idle); active--; waiters.shift()?.(); }
  }

  const DETAIL = ['title', 'author', 'authorName', 'kind', 'tags', 'poster', 'video', 'width', 'height', 'date'];
  function applyDetail(it, d) {
    for (const k of DETAIL) { const v = d[k]; if (Array.isArray(v) ? v.length && !(it[k] || []).length : v && (!it[k] || k === 'authorName')) it[k] = v; }
    it.hasPrompt = !!d.prompt; prompts?.set(it.slug, d.prompt || '');
  }
  const verOf = it => it?.lastmod || '';
  // the item with its prompt: from items/<slug>.json, or fetched once from the item page
  async function detail(slug, { quiet = false } = {}) {
    if (!validSlug(slug)) throw err('Bad reference id', 'bad_slug');
    const it = find(slug), f = file('items', `${slug}.json`), cached = readJson(f);
    if (cached && cached.ver === verOf(it) && (!cached.failed || Date.parse(cached.at) > now() - 7 * DAY)) { if (it && !cached.failed) applyDetail(it, cached); return cached; }
    if (inflight.has(slug)) return inflight.get(slug);
    const run = (async () => {
      try {
        if (!quiet) budget = Math.max(budget, 5);
        const r = await get(`${H.origin}/${slug}`), d = parseItemPage(r.text, slug, H);
        if (r.partial && !d?.prompt) throw err(`/${slug}: the transfer was cut off`, 'offline');
        const out = d ? { ...d, ver: verOf(it), at: iso() } : { slug, ver: verOf(it), at: iso(), failed: true, prompt: null, promptNote: 'unparsed' };
        mkdirSync(file('items'), { recursive: true }); writeJson(f, out);
        if (d && it) { applyDetail(it, d); if (!quiet) save(); }
        return out;
      } catch (e) {
        if (cached) return cached;
        if (quiet) throw e;
        return { slug, prompt: null, promptNote: 'unavailable', error: e.message };
      } finally { inflight.delete(slug); }
    })();
    inflight.set(slug, run); return run;
  }

  async function runSync() {
    const c = catalog(), prev = new Map(c.items.map(it => [it.slug, it])), started = iso(), first = !c.items.length && !c.newSince;
    budget = 400; sawCut = false; syncing = { done: 0, total: 2, phase: 'index' };
    const step = async fn => { try { return await fn(); } catch (e) { return { failed: e }; } finally { syncing.done++; } };
    const [lr, sr] = await Promise.all([step(() => get(`${H.origin}/llms.txt`, { etag: c.etags.llms })), step(() => get(`${H.origin}/sitemap.xml`, { etag: c.etags.sitemap }))]);
    if (lr.failed && sr.failed) throw lr.failed.code === 'offline' || sr.failed.code === 'offline' ? err(`The site did not answer (${lr.failed.message})`, 'offline') : lr.failed;
    const ll = lr.status === 200 ? parseLlms(lr.text, H) : null, sm = sr.status === 200 ? parseSitemap(sr.text, H) : null;
    // the site answers 200 to If-None-Match, so "unchanged" is also the same ETag (or the same text) as last time
    const sig = r => r.status === 200 && !r.partial ? r.etag || 'h:' + createHash('sha1').update(r.text).digest('hex') : null;
    const lSame = lr.status === 304 || (!!sig(lr) && sig(lr) === c.etags.llms), sSame = sr.status === 304 || (!!sig(sr) && sig(sr) === c.etags.sitemap);
    const same = (lSame || lr.failed) && (sSame || sr.failed) && c.items.length;
    if (!same && !(ll?.items.length || sm?.items.length)) throw err('The site answered, but no references were found in its index: the layout has probably changed', 'shape');
    if (same && c.listsAt && Date.parse(c.listsAt) > now() - DAY && c.items.every(it => it.poster)) { c.syncedAt = started; c.error = null; c.net = netMode(); save(); return; }   // nothing new: popularity is re-read once a day

    // index: who is in the gallery (llms.txt is the authority, the sitemap adds lastmod and anything llms.txt lacks)
    const index = new Map();
    if (ll?.items.length) for (const x of ll.items) index.set(x.slug, x);
    else for (const it of c.items) index.set(it.slug, { slug: it.slug });
    const maybe = [];
    for (const x of sm?.items || []) { const e = index.get(x.slug); if (e) e.lastmod = x.lastmod; else if (prev.has(x.slug) || !ll?.items.length) index.set(x.slug, { slug: x.slug, lastmod: x.lastmod, unsure: !prev.has(x.slug) }); else maybe.push(x); }
    if (sig(lr)) c.etags.llms = sig(lr); if (sig(sr)) c.etags.sitemap = sig(sr);

    // cards: one request per topic page (the small RSC payload first, the HTML as a fallback)
    const tags = [...new Set([...(sm?.tags || []), ...(ll?.tags || []), ...(c.tags || [])])].slice(0, 40), cards = new Map(), labels = { ...c.labels };
    syncing.total += tags.length; syncing.phase = 'cards'; let listed = 0;
    await Promise.all(tags.map(tag => step(async () => {
      let r = await get(`${H.origin}/tags/${tag}`, { rsc: true }).catch(e => ({ failed: e })), found = r.failed ? [] : parseCards(r.text, H);
      if (!found.length && !r.partial && netMode() !== 'limited') { r = await get(`${H.origin}/tags/${tag}`); found = parseCards(r.text, H); }
      if (r.failed) throw r.failed;
      Object.assign(labels, parseTagLabels(r.text)); if (found.length) listed++;
      for (const card of found) { const old = cards.get(card.slug); cards.set(card.slug, old ? { ...card, tags: [...new Set([...old.tags, ...card.tags])] } : card); }
    })));
    if (tags.length && !listed && !c.items.length && !ll?.items.length) throw err('The topic pages have no cards any more: the layout has probably changed', 'shape');

    // merge: previous item ← index ← card
    const items = [];
    for (const [slug, x] of new Map([...index, ...[...cards.keys()].filter(s => !index.has(s)).map(s => [s, { slug: s }])])) {
      const old = prev.get(slug), card = cards.get(slug);
      if (x.unsure && !card) { maybe.push(x); continue; }
      const it = { ...(old || {}), slug, url: `${H.origin}/${slug}` };
      for (const k of ['title', 'author', 'kind', 'rank', 'lastmod']) if (x[k]) it[k] = x[k];
      if (!x.rank && ll?.items.length) delete it.rank;
      if (card) { for (const k of ['poster', 'preview', 'video', 'width', 'height', 'date', 'publishedAt']) if (card[k]) it[k] = card[k]; if (card.tags.length) it.tags = card.tags; it.title ||= card.title; it.author ||= card.author; if (!x.kind) it.kind = card.kind; if (it.hasPrompt == null) it.hasPrompt = card.shared; }
      it.tags ||= []; it.kind ||= 'prompt';
      items.push(it);
    }
    // items no topic page showed (and unconfirmed sitemap entries) are read from their own pages before the catalog is called complete
    const need = [...items.filter(it => !it.poster || !it.tags.length || verOf(it) !== (readJson(file('items', `${it.slug}.json`))?.ver ?? verOf(it))), ...maybe.slice(0, 40)];
    syncing.total += need.length; syncing.phase = 'items';
    const base = c.items; c.items = items;   // details merge into the new list
    try {
      let i = 0; await Promise.all([0, 1].map(async () => { while (i < need.length && !stopped) { const x = need[i++]; await step(async () => {
        const d = await detail(x.slug, { quiet: true });
        if (!find(x.slug) && !d.failed && d.video) { const it = { slug: x.slug, url: `${H.origin}/${x.slug}`, lastmod: x.lastmod || '', tags: [], kind: 'prompt' }; applyDetail(it, d); items.push(it); }
      }); } }));
    } catch (e) { c.items = base; throw e; }
    if (!items.length) { c.items = base; throw err('No references could be read from the site: the layout has probably changed', 'shape'); }

    // "new": on the very first sync whatever the site published in the last two weeks, later whatever the last sync that brought something added
    const fresh = items.filter(it => !it.firstSeen);
    for (const it of fresh) it.firstSeen = first ? (it.publishedAt ? `${it.publishedAt}T00:00:00.000Z` : new Date(now() - 15 * DAY).toISOString()) : started;
    if (first) c.newSince = new Date(now() - 14 * DAY).toISOString(); else if (fresh.length) c.newSince = started;
    Object.assign(c, { syncedAt: started, source: H.origin, items, error: null, labels, tags: tags.filter(t => labels[t] || items.some(it => it.tags.includes(t))), listsAt: started, net: net = sawCut ? 'limited' : 'ok' });
    save(); log(`refs: ${items.length} references, ${first ? 0 : fresh.length} new`);
  }

  function sync({ force = false } = {}) {
    const c = catalog();
    if (job || stopped) return false;
    if (!force && c.syncedAt && c.items.length && !c.error && now() - Date.parse(c.syncedAt) < FRESH) { fill(); return false; }
    job = runSync().catch(e => { const c2 = catalog(); c2.error = { message: clip(e?.message || e, 300), code: e?.code || 'error', at: iso() }; c2.net = netMode(); save(); log('refs: sync failed: ' + c2.error.message); })
      .finally(() => { syncing = null; job = null; fill(); });
    return true;
  }
  // slow background queue: the prompt text of every item, one page at a time
  function fill() {
    if (queue || stopped || opts.fill === false) return;
    const done = new Set(existsSync(file('items')) ? readdirSync(file('items')).map(f => f.replace(/\.json$/, '')) : []);
    const todo = catalog().items.filter(it => !done.has(it.slug) || readJson(file('items', `${it.slug}.json`))?.ver !== verOf(it)).map(it => it.slug).slice(0, 300);
    if (!todo.length) return;
    details = { done: 0, total: todo.length };
    queue = (async () => {
      let bad = 0; budget = Math.max(budget, todo.length + 5);
      for (const slug of todo) { if (stopped || job || bad >= 5) break; try { const d = await detail(slug, { quiet: true }); bad = d.failed ? bad + 1 : 0; } catch { bad++; } details.done++; if (details.done % 20 === 0) save(); await sleep(detailDelay); }
      save();
    })().catch(() => {}).finally(() => { queue = null; details = null; });
  }
  function searchText() {   // prompt texts for the search box, read once
    if (prompts) return prompts; prompts = new Map();
    for (const it of catalog().items) { const d = readJson(file('items', `${it.slug}.json`)); if (d?.prompt) prompts.set(it.slug, d.prompt); }
    return prompts;
  }

  const status = () => { const c = catalog(); return { enabled: true, source: H.origin, syncedAt: c.syncedAt, syncing, error: c.error, total: c.items.length, withVideo: c.items.filter(it => it.video).length,
    withPoster: c.items.filter(it => it.poster).length, withPrompt: c.items.filter(it => it.hasPrompt).length, detailed: existsSync(file('items')) ? readdirSync(file('items')).filter(f => f.endsWith('.json')).length : 0,
    details, net: netMode(), media: netMode() === 'limited' && allowProxy ? 'proxy' : 'direct' }; };
  function list(query = {}) {
    const c = catalog(), r = queryCatalog(c, query, { now: now(), prompts: query.q ? searchText() : null });
    return { syncedAt: c.syncedAt, syncing, error: c.error, source: H.origin, media: status().media, details, ...r };
  }

  // ─── media: posters are hot-linked, this is the fallback when the browser cannot reach the CDN (only the media host, streamed, videos never touch the disk)
  function rawGet(url, range) {   // a fresh connection per request: some networks cut long transfers, short ranges get through
    return new Promise((resolve, reject) => {
      const rq = https.get(url, { agent: false, headers: { 'User-Agent': UA, Range: range }, timeout: 5000 }, r => { const ch = []; r.on('data', d => ch.push(d)); r.on('end', () => resolve({ status: r.statusCode, type: r.headers['content-type'] || '', range: r.headers['content-range'] || '', buf: Buffer.concat(ch) })); r.on('error', reject); });
      rq.on('timeout', () => rq.destroy(err('media: timed out', 'offline'))); rq.on('error', reject);
    });
  }
  async function piece(url, a, b) {
    if (mediaUrl(url, H) !== url) throw err('refused: not the media host', 'host');
    let last; for (let i = 0; i < 3; i++) { try {
      if (netMode() === 'limited' && !opts.fetch && b - a < 2 * SEG) { const r = await rawGet(url, `bytes=${a}-${b}`); if (r.status === 206) return { ...r, total: +(r.range.split('/')[1] || 0) }; throw err(`media: HTTP ${r.status}`, 'http'); }
      const r = await fetchFn(url, { headers: { 'User-Agent': UA, Range: `bytes=${a}-${b}` }, signal: AbortSignal.timeout(b - a < 2 * SEG ? 6000 : 8000) });
      if (r.status !== 206) throw err(`media: HTTP ${r.status}`, 'http');
      return { status: 206, type: r.headers.get('content-type') || '', total: +((r.headers.get('content-range') || '').split('/')[1] || 0), buf: Buffer.from(await r.arrayBuffer()) };
    } catch (e) { last = e; if (e.name === 'TimeoutError' && b - a >= 2 * SEG) { net = 'limited'; throw err('media: the transfer stalled', 'offline', { shrink: true }); } } }
    throw last;
  }
  async function stream({ req, res, send }, url) {
    if (!allowProxy) return send(res, 404, { error: 'the media proxy is switched off', code: 'refs_proxy_off' });
    if (streams >= 6) return send(res, 503, { error: 'too many previews at once', code: 'refs_busy' });
    streams++; let closed = false; res.on('close', () => { closed = true; });
    try {
      // big ranges on a normal network; when a transfer stalls (some networks cut long ones) the rest goes in short ranges, three at a time
      const parts = async (pos, b) => { for (let t = 0; ; t++) { const lim = netMode() === 'limited', size = lim ? SEG : BIG; try {
        return await Promise.all((lim ? [0, 1, 2] : [0]).map(i => pos + i * size).filter(s => s <= b).map(s => piece(url, s, Math.min(s + size - 1, b)))); } catch (e) { if (!e.shrink || t) throw e; } } };
      const m = /bytes=(\d+)-(\d*)/.exec(req.headers.range || ''), a = m ? +m[1] : 0, [head] = await parts(a, a + (netMode() === 'limited' ? SEG : BIG) - 1);
      if (!/^video\//.test(head.type) || !head.total) return send(res, 502, { error: 'the media host did not return a video', code: 'refs_media' });
      const b = m && m[2] ? Math.min(+m[2], head.total - 1) : head.total - 1;
      res.writeHead(m ? 206 : 200, { 'Content-Type': head.type, 'Content-Length': b - a + 1, 'Accept-Ranges': 'bytes', 'Cache-Control': 'private, max-age=3600', ...(m ? { 'Content-Range': `bytes ${a}-${b}/${head.total}` } : {}) });
      res.write(head.buf.subarray(0, b - a + 1));
      for (let pos = a + head.buf.length; pos <= b && !closed;) {
        for (const p of await parts(pos, b)) { if (!p.buf.length) throw err('media: empty range', 'http'); pos += p.buf.length; if (!res.write(p.buf) && !closed) await new Promise(r => { res.once('drain', r); res.once('close', r); }); }
      }
      res.end();
    } catch (e) { if (res.headersSent) res.destroy(); else send(res, 502, { error: e.message, code: 'refs_media' }); }
    finally { streams--; }
    return true;
  }
  async function poster(ctx, it) {
    const f = file('posters', `${it.slug}.webp`);
    if (!existsSync(f)) {
      if (mediaUrl(it.poster, H) !== it.poster || !it.poster) return ctx.send(ctx.res, 404, { error: 'no poster', code: 'refs_no_media' });
      const r = await fetchFn(it.poster, { headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(10000) }), buf = Buffer.from(await r.arrayBuffer());
      if (!r.ok || !/^image\//.test(r.headers.get('content-type') || '') || buf.length > 2 * 1048576) return ctx.send(ctx.res, 502, { error: 'the media host did not return an image', code: 'refs_media' });
      mkdirSync(file('posters'), { recursive: true }); writeFileSync(f + '.tmp', buf); renameSync(f + '.tmp', f);
    }
    return ctx.serveAbs(f);
  }

  async function route(ctx) {
    const { p, M, res, send, url } = ctx;
    if (p === '/api/refs' && M === 'GET') return send(res, 200, list(Object.fromEntries(url.searchParams))), true;
    if (p === '/api/refs/status' && M === 'GET') return send(res, 200, status()), true;
    if (p === '/api/refs/sync' && M === 'POST') { const started = sync({ force: true }); return send(res, 200, { ok: true, started, syncing: syncing || (job ? { done: 0, total: 0 } : null) }), true; }
    const m = p.match(/^\/api\/refs\/([^/]+)(?:\/(poster|preview|video))?$/);
    if (!m || M !== 'GET') return send(res, 404, { error: 'not found' }), true;
    if (!validSlug(m[1])) return send(res, 400, { error: 'Bad reference id', code: 'bad_slug' }), true;
    const it = find(m[1]); if (!it) return send(res, 404, { error: 'No such reference', code: 'ref_not_found' }), true;
    if (m[2] === 'poster') return await poster(ctx, it), true;
    if (m[2]) { const src = m[2] === 'preview' ? it.preview || it.video : it.video; if (!src) return send(res, 404, { error: 'no video', code: 'refs_no_media' }), true; return await stream(ctx, src), true; }
    const d = await detail(it.slug), c = catalog();
    return send(res, 200, { ...publicItem(it, c, now()), authorName: it.authorName || d.authorName || '', description: d.description || '', post: d.post || '', model: d.model || '', prompt: d.prompt || null,
      promptCode: d.prompt ? null : d.promptNote || 'not_public', promptNote: d.prompt ? null : NOTES[d.promptNote] || NOTES.not_public }), true;
  }

  return { H, dir, catalog, status, list, sync, detail, route, wait: async () => { await job; await queue; },
    start() { stopped = false; setTimeout(() => sync(), 50); timer = setInterval(() => sync(), EVERY); timer.unref?.(); },
    stop() { stopped = true; clearInterval(timer); } };
}

// ─── the feature module ──────────────────────────────────────────────────────────────────────
const OFF = /^(off|0|false|no)$/i.test(process.env.TVHEAD_REFS || '');
let main = null;
const inst = () => main ||= createRefs({ log: s => console.log('  ' + s) });
export async function init() { if (!OFF) inst().start(); }
export function dispose() { main?.stop(); }
export async function route(ctx) {
  if (ctx.p !== '/api/refs' && !ctx.p.startsWith('/api/refs/')) return false;
  if (OFF) { ctx.send(ctx.res, ctx.p === '/api/refs' || ctx.p === '/api/refs/status' ? 200 : 404, { disabled: true, enabled: false, syncedAt: null, syncing: null, error: null, total: 0, all: 0, newCount: 0, categories: [], items: [] }); return true; }
  return inst().route(ctx);
}
