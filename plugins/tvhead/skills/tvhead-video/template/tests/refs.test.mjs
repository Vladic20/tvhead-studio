// References: parsers on trimmed real pages (tests/fixtures/refs/), catalog queries, the sync against a fake site, fail-soft behaviour. No network.
import { test, after } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, rmSync, existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { UA, validSlug, hostsOf, mediaUrl, parseSitemap, parseLlms, parseCards, parseTagLabels, parseItemPage, flightOf, queryCatalog, createRefs } from '../app/refs.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url)), FIX = path.join(HERE, 'fixtures', 'refs'), TMP = path.join(HERE, '.tmp', `refs-${process.pid}`);
const fx = f => readFileSync(path.join(FIX, f), 'utf8');
after(() => rmSync(TMP, { recursive: true, force: true }));

// a fake prompt-motion.com: pages by path, every call recorded
function fakeSite(pages, { etag } = {}) {
  const calls = []; let active = 0, peak = 0;
  const fetch = async (url, o = {}) => {
    const u = new URL(url); calls.push({ url, path: u.pathname, host: u.host, headers: o.headers || {} });
    active++; peak = Math.max(peak, active); await new Promise(r => setTimeout(r, 2)); active--;
    const page = pages[u.pathname];
    if (page === undefined) return new Response('not found', { status: 404 });
    if (page instanceof Error) throw page;
    if (etag && o.headers?.['If-None-Match'] === etag) return new Response(null, { status: 304 });
    return new Response(page, { status: 200, headers: etag ? { etag } : {} });
  };
  return { fetch, calls, peak: () => peak };
}
const SITE = () => ({ '/llms.txt': fx('llms.txt'), '/sitemap.xml': fx('sitemap.xml'), '/tags/phone': fx('tag-phone.rsc'), '/tags/charts': fx('tag-charts.html'),
  '/zaqailo-212ad3': fx('zaqailo-212ad3.html'), '/lexnlin-f9b3bd8': fx('lexnlin-f9b3bd8.html') });
let n = 0;
const store = (site, extra = {}) => createRefs({ dir: path.join(TMP, `c${++n}`), fetch: site.fetch, delay: 0, detailDelay: 0, fill: false, ...extra });
const runSync = async (r, force = true) => { r.sync({ force }); await r.wait(); return r.catalog(); };

test('slug validation', () => {
  for (const ok of ['zaqailo-212ad3', 'LexnLin-f9b3bd8', 'a', 'ai_baymax-0ef9dd']) assert.equal(validSlug(ok), true, ok);
  for (const bad of ['', '../etc', 'a/b', '-x', 'a b', 'a.b', 'x'.repeat(82), 'about', 'api', 'tags', null, 5, 'a%2fb', 'a?b']) assert.equal(validSlug(bad), false, String(bad));
});

test('hosts: only https media on the media host is kept', () => {
  const H = hostsOf('https://prompt-motion.com/');
  assert.deepEqual(H, { origin: 'https://prompt-motion.com', host: 'prompt-motion.com', media: 'media.prompt-motion.com' });
  assert.equal(mediaUrl('https://media.prompt-motion.com/a/poster.1.webp', H), 'https://media.prompt-motion.com/a/poster.1.webp');
  for (const bad of ['http://media.prompt-motion.com/a.webp', 'https://evil.example/a.webp', 'https://media.prompt-motion.com.evil.example/a.webp', 'javascript:alert(1)', '/local/file', '', null]) assert.equal(mediaUrl(bad, H), '');
  assert.equal(hostsOf('file:///etc/passwd').origin, 'https://prompt-motion.com');
});

test('sitemap: item pages with lastmod, topic pages, no static pages', () => {
  const sm = parseSitemap(fx('sitemap.xml'));
  assert.equal(sm.items.length, 8);
  assert.deepEqual(sm.items.find(x => x.slug === 'lexnlin-f9b3bd8'), { slug: 'lexnlin-f9b3bd8', lastmod: '2026-10-21' });
  assert.ok(sm.items.every(x => validSlug(x.slug) && /^\d{4}-\d\d-\d\d$/.test(x.lastmod)));
  assert.ok(!sm.items.some(x => ['about', 'templates', 'customize', 'blog'].includes(x.slug)));
  assert.equal(sm.tags.length, 11); assert.ok(sm.tags.includes('kinetic-type'));
  assert.deepEqual(parseSitemap('<urlset><url><loc>https://evil.example/zaqailo-212ad3</loc></url></urlset>').items, []);
});

test('llms.txt: the gallery in popularity order with author and kind', () => {
  const ll = parseLlms(fx('llms.txt'));
  assert.equal(ll.items.length, 8);
  assert.deepEqual(ll.items[0], { slug: 'stephanlivera-df17a2', title: 'Claude motion designer showreel', author: 'stephanlivera', kind: 'prompt', rank: 1 });
  assert.deepEqual(ll.items.filter(x => x.kind === 'skill').map(x => x.slug), ['lexnlin-f9b3bd8']);
  assert.deepEqual(ll.items.map(x => x.rank), [1, 2, 3, 4, 5, 6, 7, 8]);
  assert.equal(ll.tags.length, 11);
});

test('topic pages: cards from the RSC payload and from the HTML', () => {
  const rsc = parseCards(fx('tag-phone.rsc')), html = parseCards(fx('tag-charts.html'));
  assert.equal(rsc.length, 5); assert.equal(html.length, 6);
  const c = html.find(x => x.slug === 'lexnlin-f9b3bd8');
  assert.equal(c.kind, 'skill'); assert.equal(c.author, 'LexnLin'); assert.deepEqual(c.tags, ['product-ui', 'charts']);
  assert.match(c.poster, /^https:\/\/media\.prompt-motion\.com\/lexnlin-f9b3bd8\/poster\.[0-9a-f]+\.webp$/);
  assert.match(c.preview, /\/preview\.[0-9a-f]+\.mp4$/); assert.match(c.video, /\/video\.[0-9a-f]+\.mp4$/);
  assert.equal(c.width, 1920); assert.equal(c.publishedAt, '2026-10-21');
  for (const x of [...rsc, ...html]) { assert.ok(validSlug(x.slug)); assert.ok(x.poster && x.video && x.tags.length); }
  assert.equal(parseTagLabels(fx('tag-phone.rsc'))['kinetic-type'], 'Kinetic type');
  // a body cut off mid-way still gives the cards that arrived
  const cut = fx('tag-phone.rsc'); assert.equal(parseCards(cut.slice(0, cut.indexOf('{"slug"', cut.indexOf('{"slug"') + 10) + 700)).length, 1);
  // media on a foreign host is dropped, a bad slug drops the card
  assert.equal(parseCards('{"slug":"x-1","handle":"x","poster":"https://evil.example/p.webp","video":"https://evil.example/v.mp4"}')[0].poster, '');
  assert.equal(parseCards('{"slug":"../x","handle":"x","poster":"https://media.prompt-motion.com/p.webp"}').length, 0);
});

test('item page: a prompt', () => {
  const d = parseItemPage(fx('zaqailo-212ad3.html'), 'zaqailo-212ad3');
  assert.equal(d.title, 'Motion designer showreel'); assert.equal(d.author, 'zaqailo'); assert.equal(d.authorName, 'Oluwasubomi'); assert.equal(d.kind, 'prompt');
  assert.deepEqual(d.tags, ['kinetic-type', 'shapes', 'particles', 'music']);
  assert.equal(d.poster, 'https://media.prompt-motion.com/zaqailo-the-consistency-of-opus/poster.7fc593d3.webp');
  assert.equal(d.video, 'https://media.prompt-motion.com/zaqailo-the-consistency-of-opus/video.ea02cc62.mp4');
  assert.match(d.prompt, /^make a dynamic 15-second motion graphics video/); assert.match(d.prompt, /résumé/); assert.equal(d.promptNote, null);
  assert.equal(d.date, '2026-09-26'); assert.equal(d.width, 1920); assert.equal(d.model, 'Opus 5.5'); assert.match(d.post, /^https:\/\/x\.com\/zaqailo\/status\/\d+$/);
});

test('item page: a skill', () => {
  const d = parseItemPage(fx('lexnlin-f9b3bd8.html'), 'lexnlin-f9b3bd8');
  assert.equal(d.kind, 'skill'); assert.equal(d.author, 'LexnLin'); assert.deepEqual(d.tags, ['product-ui', 'charts']);
  assert.match(d.prompt, /^A design skill/); assert.match(d.prompt, /npx skills add https:\/\/github\.com\/Leonxlnx\/taste-skill/);
  assert.match(d.video, /^https:\/\/media\.prompt-motion\.com\/lexnlin-f9b3bd8\/video\./);
});

test('item page: long prompts stored as a text row, and no prompt at all', () => {
  const text = 'Line one «кавычки»\nline two "quoted" {x}', len = Buffer.byteLength(text).toString(16);
  const ld = '<script type="application/ld+json">{"@type":"VideoObject","name":"T","contentUrl":"https://media.prompt-motion.com/a/video.1.mp4","creator":{"url":"https://x.com/someone"}}</script>';
  const page = flight => `${ld}<script>self.__next_f.push([1,${JSON.stringify(flight)}])</script>`;
  assert.equal(parseItemPage(page(`1:["$","x",null,{"prompt":"$2f","translation":"$undefined"}]\n2f:T${len},${text}3:null\n`), 'a-1').prompt, text);
  const none = parseItemPage(page('1:["$","x",null,{"prompt":"$undefined"}]\n'), 'a-1');
  assert.equal(none.prompt, null); assert.equal(none.promptNote, 'not_public'); assert.equal(none.author, 'someone');
});

test('garbage in, nothing out (no throw)', () => {
  for (const junk of ['', '<html><body>503</body></html>', '{"slug":', 'self.__next_f.push([1,"broken', '\u0000\u0001', '<url><loc>::::</loc></url>', '- [x](not a url): by @a', null, undefined, 42]) {
    assert.deepEqual(parseSitemap(junk), { items: [], tags: [] }); assert.deepEqual(parseLlms(junk), { items: [], tags: [] });
    assert.deepEqual(parseCards(junk), []); assert.deepEqual(parseTagLabels(junk), {}); assert.equal(parseItemPage(junk, 'a-1'), null); assert.equal(typeof flightOf(junk), 'string');
  }
  assert.equal(parseItemPage('<script type="application/ld+json">{not json</script><meta property="og:image" content="https://evil.example/x.webp">', 'a-1'), null);
});

test('catalog: filters, search, sorting, paging, counts', () => {
  const now = Date.parse('2026-11-27T12:00:00Z');
  const cat = { newSince: '2026-11-20T00:00:00.000Z', tags: ['charts', 'phone'], labels: { charts: 'Charts' }, items: [
    { slug: 'a-1', title: 'Alpha chart', author: 'ann', kind: 'prompt', tags: ['charts'], rank: 2, publishedAt: '2026-10-05', firstSeen: '2026-10-05T00:00:00.000Z', video: 'v' },
    { slug: 'b-2', title: 'Beta phone', author: 'Bob', kind: 'skill', tags: ['phone', 'charts'], rank: 1, publishedAt: '2026-11-26', firstSeen: '2026-11-26T00:00:00.000Z' },
    { slug: 'c-3', title: 'Gamma', author: 'cy', kind: 'prompt', tags: [], publishedAt: '2026-11-01', firstSeen: '2026-11-01T00:00:00.000Z' }] };
  const q = o => queryCatalog(cat, o, { now, prompts: new Map([['c-3', 'a lighthouse at night']]) }), ids = r => r.items.map(x => x.slug);
  assert.deepEqual(ids(q({})), ['b-2', 'a-1', 'c-3']);                       // popular: by rank, unranked last
  assert.deepEqual(ids(q({ sort: 'new' })), ['b-2', 'c-3', 'a-1']);
  assert.deepEqual(ids(q({ tag: 'charts' })), ['b-2', 'a-1']); assert.deepEqual(ids(q({ kind: 'skill' })), ['b-2']); assert.deepEqual(ids(q({ kind: 'nonsense' })), ['b-2', 'a-1', 'c-3']);
  assert.deepEqual(ids(q({ q: 'BOB' })), ['b-2']); assert.deepEqual(ids(q({ q: 'chart alpha' })), ['a-1']); assert.deepEqual(ids(q({ q: 'lighthouse' })), ['c-3']); assert.deepEqual(ids(q({ q: 'zzz' })), []);
  const page = q({ limit: 1, offset: 1 }); assert.deepEqual(ids(page), ['a-1']); assert.equal(page.total, 3);
  assert.equal(q({ limit: 0 }).items.length, 0);
  assert.deepEqual(q({}).categories, [{ id: 'charts', label: 'Charts', count: 2 }, { id: 'phone', label: 'Phone', count: 1 }]);
  assert.equal(q({}).newCount, 1); assert.equal(q({}).items[0].isNew, true); assert.equal(q({ since: '2026-10-31T00:00:00Z' }).newCount, 2);
  assert.deepEqual(queryCatalog(null, {}).items, []);
});

test('sync: builds the catalog politely from llms.txt, the sitemap, topic pages and item pages', async () => {
  const site = fakeSite(SITE()), r = store(site), cat = await runSync(r);
  assert.equal(cat.error, null); assert.ok(cat.syncedAt);
  const by = Object.fromEntries(cat.items.map(it => [it.slug, it]));
  for (const s of parseLlms(fx('llms.txt')).items) assert.ok(by[s.slug], s.slug);
  assert.equal(by['stephanlivera-df17a2'].rank, 1); assert.equal(by['lexnlin-f9b3bd8'].kind, 'skill'); assert.equal(by['lexnlin-f9b3bd8'].lastmod, '2026-10-21');
  assert.match(by['twoclipping-5cba86'].preview, /preview\.[0-9a-f]+\.mp4$/);                       // from a topic card
  assert.match(by['zaqailo-212ad3'].video, /video\.ea02cc62\.mp4$/); assert.equal(by['zaqailo-212ad3'].hasPrompt, true);   // no topic page had it: read from its own page
  assert.ok(cat.items.every(it => validSlug(it.slug) && it.url === `https://prompt-motion.com/${it.slug}` && it.firstSeen));
  assert.ok(site.calls.every(c => c.host === 'prompt-motion.com' && c.headers['User-Agent'] === UA && !c.path.startsWith('/api')));
  assert.ok(site.peak() <= 3, `concurrency ${site.peak()}`);
  assert.ok(existsSync(path.join(r.dir, 'catalog.json')) && existsSync(path.join(r.dir, 'items', 'zaqailo-212ad3.json')));
  const list = r.list({ tag: 'charts' }); assert.ok(list.total >= 4); assert.equal(list.categories.find(c => c.id === 'charts').label, 'Charts'); assert.equal(list.syncing, null);
  // a fresh cache is not refetched on a quick restart
  const before = site.calls.length; assert.equal(r.sync(), false); await r.wait(); assert.equal(site.calls.length, before);
});

test('sync: a new item on the site becomes "new"; cached details are not refetched', async () => {
  const pages = SITE(), site = fakeSite(pages), r = store(site);
  const c1 = await runSync(r); assert.ok(!c1.items.some(it => it.slug === 'newbie-abc123'));
  pages['/llms.txt'] += '- [Fresh thing](https://prompt-motion.com/newbie-abc123): by @newbie, prompt\n';
  pages['/newbie-abc123'] = fx('zaqailo-212ad3.html');
  const mark = site.calls.length, c2 = await runSync(r), it = c2.items.find(x => x.slug === 'newbie-abc123');
  assert.ok(it && it.firstSeen >= c2.newSince);
  assert.deepEqual(r.list({}).items.filter(x => x.isNew).map(x => x.slug), ['newbie-abc123']);
  assert.equal(site.calls.slice(mark).filter(c => c.path === '/zaqailo-212ad3').length, 0);
});

test('sync: fails soft and keeps the old catalog', async () => {
  const pages = SITE(), site = fakeSite(pages), r = store(site), good = (await runSync(r)).items.length;
  for (const k of Object.keys(pages)) pages[k] = '<html><body>totally different site</body></html>';
  const c = await runSync(r);
  assert.equal(c.items.length, good); assert.equal(c.error.code, 'shape'); assert.match(c.error.message, /layout/); assert.equal(r.list({}).error.code, 'shape');
  for (const k of Object.keys(pages)) pages[k] = new TypeError('fetch failed');
  const c2 = await runSync(r); assert.equal(c2.items.length, good); assert.equal(c2.error.code, 'offline'); assert.equal(r.status().syncing, null);
  // an empty cache and a dead site: an empty catalog with an error, no throw
  const dead = store(fakeSite({})), c3 = await runSync(dead); assert.deepEqual(c3.items, []); assert.ok(c3.error);
});

test('sync: conditional requests, nothing changed means two requests', async () => {
  const one = fx('zaqailo-212ad3.html'), site = fakeSite({ ...SITE(), '/stephanlivera-df17a2': one, '/itsolelehmann-e47532': one }, { etag: '"v1"' }), r = store(site); await runSync(r);
  const mark = site.calls.length; await runSync(r); const again = site.calls.slice(mark);
  assert.deepEqual(again.map(c => c.path).sort(), ['/llms.txt', '/sitemap.xml']); assert.ok(again.every(c => c.headers['If-None-Match'] === '"v1"'));
  // a site that ignores If-None-Match and sends no ETag: the same text counts as unchanged
  const plain = fakeSite({ ...SITE(), '/stephanlivera-df17a2': one, '/itsolelehmann-e47532': one }), r2 = store(plain); await runSync(r2);
  const m2 = plain.calls.length; await runSync(r2); assert.deepEqual(plain.calls.slice(m2).map(c => c.path).sort(), ['/llms.txt', '/sitemap.xml']);
});

test('background queue fills the prompts; routes validate ids', async () => {
  const site = fakeSite(SITE()), r = store(site, { fill: true }); await runSync(r);
  assert.ok(existsSync(path.join(r.dir, 'items', 'lexnlin-f9b3bd8.json')));
  assert.deepEqual(r.list({ q: 'design-taste-frontend' }).items.map(x => x.slug), ['lexnlin-f9b3bd8']);   // search reaches the prompt text
  const call = async (p, M = 'GET') => { let out; const url = new URL(p, 'http://x'), ctx = { p: url.pathname, M, url, req: { headers: {} }, res: {}, send: (res, code, body) => { out = { code, body }; }, serveAbs: f => { out = { code: 200, file: f }; } }; assert.equal(await r.route(ctx), true); return out; };
  const d = await call('/api/refs/lexnlin-f9b3bd8'); assert.equal(d.code, 200); assert.equal(d.body.kind, 'skill'); assert.match(d.body.prompt, /npx skills add/); assert.equal(d.body.promptNote, null);
  const np = await call('/api/refs/stephanlivera-df17a2'); assert.equal(np.body.prompt, null); assert.equal(np.body.promptCode, 'unavailable'); assert.ok(np.body.promptNote);
  assert.equal((await call('/api/refs/..%2f..%2fsecret')).code, 400); assert.equal((await call('/api/refs/a.b')).code, 400);
  assert.equal((await call('/api/refs/nobody-000000')).code, 404); assert.equal((await call('/api/refs/nobody-000000/video')).code, 404);
  assert.equal((await call('/api/refs/status')).body.total, r.catalog().items.length); assert.equal((await call('/api/refs?limit=2')).body.items.length, 2);
  assert.equal((await call('/api/refs/sync', 'POST')).body.ok, true); await r.wait();
});

test('ui strings: every refs.* key used in ui/refs.js exists in Russian and English', () => {
  const js = readFileSync(path.join(HERE, '..', 'app', 'ui', 'refs.js'), 'utf8'), cut = js.indexOf('(() => {');
  const I18N = { ru: {}, en: {} }; new Function('I18N', js.slice(0, cut))(I18N);
  const ru = Object.keys(I18N.ru), en = Object.keys(I18N.en);
  assert.ok(ru.length > 60 && ru.every(k => k.startsWith('refs.')));
  assert.deepEqual(ru.filter(k => !(k in I18N.en)), [], 'missing in en'); assert.deepEqual(en.filter(k => !(k in I18N.ru)), [], 'missing in ru');
  for (const k of ru) for (const v of new Set([...I18N.ru[k].matchAll(/\{(\w+)\}/g)].map(m => m[1]))) assert.ok(I18N.en[k].includes(`{${v}}`), `${k}: {${v}} missing in en`);
  const used = [...new Set([...js.slice(cut).matchAll(/'(refs\.[\w.-]*)'/g)].map(m => m[1]))].filter(k => !['refs.sort', 'refs.paused', 'refs.seen'].includes(k));   // those three are localStorage keys
  assert.ok(used.length > 40);
  for (const k of used) assert.ok(k.endsWith('.') ? ru.some(x => x.startsWith(k)) : k in I18N.ru, `unknown key ${k}`);
  assert.deepEqual(ru.filter(k => !used.some(u => u === k || (u.endsWith('.') && k.startsWith(u)))), [], 'unused keys');
});
