// References tab: a gallery of motion references synced by app/refs.mjs from Prompt Motion. Reference only: every card names its author and links
// to the original page; previews stream from their CDN (or through /api/refs/<slug>/preview when the browser cannot reach it).
// "Use as reference" → TVH.emit('ref:use', ref), "Start a video like this" → TVH.emit('plan:idea', { idea: '', references: [ref] }).
Object.assign(I18N.ru, {
  'refs.h': 'Референсы', 'refs.search': 'Поиск: автор, название, слово из промпта', 'refs.kind.aria': 'Тип', 'refs.kind.all': 'Все', 'refs.kind.prompt': 'Промпт', 'refs.kind.skill': 'Скилл',
  'refs.sort.aria': 'Порядок', 'refs.sort.popular': 'Популярные', 'refs.sort.new': 'Новые', 'refs.pause': 'Не проигрывать превью', 'refs.refresh': 'Обновить', 'refs.refresh.busy': 'Обновляю…',
  'refs.cats.aria': 'Категория', 'refs.cat.all': 'Все', 'refs.credit': 'Источник: <a href="https://prompt-motion.com/" target="_blank" rel="noopener">Prompt Motion</a>. Это только референсы: права на ролики остаются у авторов.',
  'refs.status.sync': 'Обновляю… {done}/{total}', 'refs.status.start': 'Обновляю…', 'refs.status.ok': 'обновлено {ago} · референсов: {n}', 'refs.status.new': ' · новых: {n}', 'refs.status.never': 'каталог ещё не загружен',
  'refs.status.shown': ' · найдено: {n}', 'refs.status.prompts': ' · читаю промпты {done}/{total}',
  'refs.ago.now': 'только что', 'refs.ago.min': '{n} мин назад', 'refs.ago.h': '{n} ч назад', 'refs.ago.d': '{n} дн назад',
  'refs.new': 'новое', 'refs.card.aria': '{title}, автор @{author}', 'refs.more': 'Показать ещё {n}', 'refs.untitled': 'Без названия',
  'refs.first.h': 'Собираю каталог', 'refs.first.p': 'Первая загрузка занимает около минуты: читаю список роликов с prompt-motion.com. Карточки появятся сами.',
  'refs.empty.h': 'Каталог пуст', 'refs.empty.p': 'Нажми «Обновить», чтобы загрузить референсы с Prompt Motion.',
  'refs.none.h': 'Ничего не нашлось', 'refs.none.p': 'Попробуй другое слово или сбрось фильтры.', 'refs.reset': 'Сбросить фильтры',
  'refs.off.h': 'Референсы выключены', 'refs.off.p': 'Вкладка отключена переменной TVHEAD_REFS=off. Убери её и перезапусти приложение.',
  'refs.err.offline': 'Не получилось связаться с prompt-motion.com: проверь интернет и нажми «Обновить».', 'refs.err.shape': 'Сайт Prompt Motion, похоже, изменил вёрстку, и список не читается. Референсы можно посмотреть на самом сайте, а здесь нужно обновление приложения.',
  'refs.err.other': 'Обновление не удалось: {msg}', 'refs.err.cached': 'Показываю сохранённый каталог ({ago}).', 'refs.err.site': 'Открыть prompt-motion.com', 'refs.err.load': 'Сервер приложения не ответил: {msg}',
  'refs.d.by': 'Автор', 'refs.d.open': 'Открыть на Prompt Motion', 'refs.d.post': 'Пост автора', 'refs.d.prompt': 'Промпт', 'refs.d.skill': 'Скилл', 'refs.d.copy': 'Скопировать', 'refs.d.copied': 'Скопировано',
  'refs.d.loading': 'Загружаю текст…', 'refs.d.none.not_public': 'Автор не публиковал промпт к этому ролику.', 'refs.d.none.unavailable': 'Не получилось загрузить страницу с промптом. Он есть на странице оригинала.',
  'refs.d.none.unparsed': 'Страница изменилась, и текст не читается. Он есть на странице оригинала.', 'refs.d.novideo': 'Видео не загрузилось. Его можно посмотреть на странице оригинала.',
  'refs.d.use': 'Взять как референс', 'refs.d.like': 'Начать ролик в таком духе', 'refs.d.close': 'Закрыть', 'refs.d.model': 'Модель: {m}',
  'refs.keep.h': 'Что взять из этого ролика?', 'refs.keep.order': 'Порядок появления элементов', 'refs.keep.rhythm': 'Ритм и тайминг', 'refs.keep.camera': 'Движение камеры', 'refs.keep.type': 'Работу с типографикой',
  'refs.keep.trans': 'Переходы между сценами', 'refs.keep.colour': 'Цветовое настроение', 'refs.keep.colour.hint': 'обычно нет: цвета остаются нашими', 'refs.keep.more': 'Что ещё важно', 'refs.keep.more.ph': 'Например: как цифры собираются из частиц',
  'refs.keep.add': 'Добавить в план', 'refs.keep.back': 'Назад', 'refs.keep.none': 'Отметь хотя бы один пункт или напиши, что взять.',
  'refs.toast.use': 'Референс добавлен в план: «{title}», @{author}', 'refs.toast.like': 'Начинаем план по референсу «{title}», @{author}',
  'refs.tag.product-ui': 'Интерфейсы', 'refs.tag.phone': 'Телефон', 'refs.tag.charts': 'Графики', 'refs.tag.diagrams': 'Схемы', 'refs.tag.kinetic-type': 'Кинетическая типографика', 'refs.tag.shapes': 'Фигуры',
  'refs.tag.particles': 'Частицы', 'refs.tag.characters': 'Персонажи', 'refs.tag.photos': 'Фото', 'refs.tag.music': 'Музыка', 'refs.tag.code': 'Код',
});
Object.assign(I18N.en, {
  'refs.h': 'References', 'refs.search': 'Search: author, title, a word from the prompt', 'refs.kind.aria': 'Kind', 'refs.kind.all': 'All', 'refs.kind.prompt': 'Prompt', 'refs.kind.skill': 'Skill',
  'refs.sort.aria': 'Order', 'refs.sort.popular': 'Popular', 'refs.sort.new': 'New', 'refs.pause': 'Pause previews', 'refs.refresh': 'Refresh', 'refs.refresh.busy': 'Updating…',
  'refs.cats.aria': 'Category', 'refs.cat.all': 'All', 'refs.credit': 'Source: <a href="https://prompt-motion.com/" target="_blank" rel="noopener">Prompt Motion</a>. References only: authors keep their rights.',
  'refs.status.sync': 'Updating… {done}/{total}', 'refs.status.start': 'Updating…', 'refs.status.ok': 'updated {ago} · {n} references', 'refs.status.new': ' · {n} new', 'refs.status.never': 'the catalogue is not loaded yet',
  'refs.status.shown': ' · {n} found', 'refs.status.prompts': ' · reading prompts {done}/{total}',
  'refs.ago.now': 'just now', 'refs.ago.min': '{n} min ago', 'refs.ago.h': '{n} h ago', 'refs.ago.d': '{n} d ago',
  'refs.new': 'new', 'refs.card.aria': '{title}, by @{author}', 'refs.more': 'Show {n} more', 'refs.untitled': 'Untitled',
  'refs.first.h': 'Building the catalogue', 'refs.first.p': 'The first load takes about a minute: reading the list of videos from prompt-motion.com. Cards will appear on their own.',
  'refs.empty.h': 'The catalogue is empty', 'refs.empty.p': 'Press “Refresh” to load references from Prompt Motion.',
  'refs.none.h': 'Nothing found', 'refs.none.p': 'Try another word or reset the filters.', 'refs.reset': 'Reset filters',
  'refs.off.h': 'References are switched off', 'refs.off.p': 'The tab is disabled by TVHEAD_REFS=off. Remove it and restart the app.',
  'refs.err.offline': 'Could not reach prompt-motion.com: check the connection and press “Refresh”.', 'refs.err.shape': 'Prompt Motion seems to have changed its layout, so the list cannot be read. You can browse the references on the site itself; this tab needs an app update.',
  'refs.err.other': 'The update failed: {msg}', 'refs.err.cached': 'Showing the saved catalogue ({ago}).', 'refs.err.site': 'Open prompt-motion.com', 'refs.err.load': 'The app server did not answer: {msg}',
  'refs.d.by': 'Author', 'refs.d.open': 'Open on Prompt Motion', 'refs.d.post': 'Author’s post', 'refs.d.prompt': 'Prompt', 'refs.d.skill': 'Skill', 'refs.d.copy': 'Copy', 'refs.d.copied': 'Copied',
  'refs.d.loading': 'Loading the text…', 'refs.d.none.not_public': 'The author did not share the prompt for this video.', 'refs.d.none.unavailable': 'Could not load the page with the prompt. It is on the original page.',
  'refs.d.none.unparsed': 'The page has changed and the text cannot be read. It is on the original page.', 'refs.d.novideo': 'The video did not load. You can watch it on the original page.',
  'refs.d.use': 'Use as reference', 'refs.d.like': 'Start a video like this', 'refs.d.close': 'Close', 'refs.d.model': 'Model: {m}',
  'refs.keep.h': 'What should we keep from it?', 'refs.keep.order': 'Order of elements', 'refs.keep.rhythm': 'Rhythm and timing', 'refs.keep.camera': 'Camera movement', 'refs.keep.type': 'Typography treatment',
  'refs.keep.trans': 'Transitions between scenes', 'refs.keep.colour': 'Colour mood', 'refs.keep.colour.hint': 'usually not: our colours stay ours', 'refs.keep.more': 'Anything else', 'refs.keep.more.ph': 'For example: how the numbers assemble from particles',
  'refs.keep.add': 'Add to the plan', 'refs.keep.back': 'Back', 'refs.keep.none': 'Tick at least one item or write what to keep.',
  'refs.toast.use': 'Reference added to the plan: “{title}” by @{author}', 'refs.toast.like': 'Starting a plan from the reference “{title}” by @{author}',
  'refs.tag.product-ui': 'Product UI', 'refs.tag.phone': 'Phone', 'refs.tag.charts': 'Charts', 'refs.tag.diagrams': 'Diagrams', 'refs.tag.kinetic-type': 'Kinetic type', 'refs.tag.shapes': 'Shapes',
  'refs.tag.particles': 'Particles', 'refs.tag.characters': 'Characters', 'refs.tag.photos': 'Photos', 'refs.tag.music': 'Music', 'refs.tag.code': 'Code',
});

(() => {
  const view = $('#refsView'); if (!view) return;
  const PAGE = 48, KEEP = [['order', true], ['rhythm', true], ['camera', true], ['type', true], ['trans', true], ['colour', false]];
  const S = { built: false, data: null, items: [], q: '', tag: '', kind: '', sort: LS.get('refs.sort', 'popular') === 'new' ? 'new' : 'popular', shown: PAGE, paused: !!LS.get('refs.paused', false),
    via: null, loadErr: null, poll: null, seq: 0, open: null, hover: null, hoverT: null, qT: null };
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const q = s => view.querySelector(s);
  const tagLabel = (id, label) => I18N.en['refs.tag.' + id] ? t('refs.tag.' + id) : label || id;
  const kindLabel = k => t(k === 'skill' ? 'refs.kind.skill' : 'refs.kind.prompt');
  const ago = iso => { const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 60000)); return m < 1 ? t('refs.ago.now') : m < 60 ? t('refs.ago.min', { n: m }) : m < 48 * 60 ? t('refs.ago.h', { n: Math.round(m / 60) }) : t('refs.ago.d', { n: Math.round(m / 1440) }); };
  // only https links to the outside, never javascript: or data:
  const safe = u => /^https:\/\/[^\s"'<>]+$/.test(String(u || '')) ? String(u) : '';
  const src = (it, what) => S.via === 'proxy' ? `/api/refs/${encodeURIComponent(it.slug)}/${what}` : safe(what === 'preview' ? it.preview || it.video : it.video);

  function build() {
    view.innerHTML = `<section class="work refs-work">
      <div class="refs-head">
        <div class="refs-top"><h2>${h(t('refs.h'))}</h2><p class="meta refs-status" id="refsStatus" role="status" aria-live="polite"></p>
          <button type="button" class="btn" id="refsRefresh">${h(t('refs.refresh'))}</button></div>
        <div class="refs-tools">
          <input type="search" id="refsQ" placeholder="${h(t('refs.search'))}" aria-label="${h(t('refs.search'))}" value="${h(S.q)}" autocomplete="off">
          <div class="seg small" role="radiogroup" id="refsKind" aria-label="${h(t('refs.kind.aria'))}">${[['', 'all'], ['prompt', 'prompt'], ['skill', 'skill']].map(([v, k]) => `<button type="button" role="radio" data-kind="${v}" aria-checked="${S.kind === v}">${h(t('refs.kind.' + k))}</button>`).join('')}</div>
          <div class="seg small" role="radiogroup" id="refsSort" aria-label="${h(t('refs.sort.aria'))}">${['popular', 'new'].map(v => `<button type="button" role="radio" data-sort="${v}" aria-checked="${S.sort === v}">${h(t('refs.sort.' + v))}</button>`).join('')}</div>
          <label class="check refs-pause"><input type="checkbox" id="refsPause"${S.paused ? ' checked' : ''}> <span>${h(t('refs.pause'))}</span></label>
        </div>
        <div class="refs-cats" id="refsCats" role="radiogroup" aria-label="${h(t('refs.cats.aria'))}"></div>
        <p class="hint refs-credit">${t('refs.credit')}</p>
      </div>
      <div id="refsNote"></div>
      <div class="mgrid refs-grid" id="refsGrid"></div>
      <div class="refs-more" id="refsMoreBox" hidden><button type="button" class="btn" id="refsMore"></button></div>
    </section>
    <dialog class="refs-dlg" id="refsDlg" aria-labelledby="refsDlgTitle"></dialog>`;
    S.built = true;
    q('#refsQ').addEventListener('input', e => { S.q = e.target.value; clearTimeout(S.qT); S.qT = setTimeout(() => load(), 220); });
    q('#refsKind').addEventListener('click', e => { const b = e.target.closest('[data-kind]'); if (b) { S.kind = b.dataset.kind; seg('#refsKind', b); load(); } });
    q('#refsSort').addEventListener('click', e => { const b = e.target.closest('[data-sort]'); if (b) { S.sort = b.dataset.sort; LS.set('refs.sort', S.sort); seg('#refsSort', b); load(); } });
    q('#refsCats').addEventListener('click', e => { const b = e.target.closest('[data-tag]'); if (b) { S.tag = b.dataset.tag; load(); } });
    q('#refsPause').addEventListener('change', e => { S.paused = e.target.checked; LS.set('refs.paused', S.paused); stopPreview(); });
    q('#refsRefresh').addEventListener('click', refresh);
    q('#refsMore').addEventListener('click', () => { const from = S.shown; S.shown += PAGE; drawGrid(from); });
    q('#refsNote').addEventListener('click', e => { if (e.target.closest('[data-reset]')) { S.q = ''; S.tag = ''; S.kind = ''; build(); load(); } });
    const grid = q('#refsGrid');
    grid.addEventListener('click', e => { const c = e.target.closest('.refs-card'); if (c) openItem(c.dataset.slug, c); });
    grid.addEventListener('mouseover', e => { const c = e.target.closest('.refs-card'); if (c && c !== S.hover) startPreview(c); });
    grid.addEventListener('mouseout', e => { const c = e.target.closest('.refs-card'); if (c && !c.contains(e.relatedTarget)) stopPreview(c); });
    grid.addEventListener('focusin', e => { const c = e.target.closest('.refs-card'); if (c && c !== S.hover) startPreview(c); });
    grid.addEventListener('focusout', e => { const c = e.target.closest('.refs-card'); if (c) stopPreview(c); });
    grid.addEventListener('error', e => { if (e.target.tagName === 'IMG') posterFailed(e.target); }, true);
    const dlg = q('#refsDlg');
    dlg.addEventListener('close', closed);
    dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
    if ('IntersectionObserver' in window) new IntersectionObserver(es => { if (es.some(x => x.isIntersecting) && S.shown < S.items.length && !view.hidden) { const from = S.shown; S.shown += PAGE; drawGrid(from); } }, { rootMargin: '600px' }).observe(q('#refsMoreBox'));
  }
  const seg = (sel, on) => q(sel).querySelectorAll('button').forEach(b => b.setAttribute('aria-checked', String(b === on)));

  // ─── data ────────────────────────────────────────────────────────
  async function load(keep) {
    const seq = ++S.seq, p = new URLSearchParams({ limit: '1000', sort: S.sort });
    if (S.q.trim()) p.set('q', S.q.trim()); if (S.tag) p.set('tag', S.tag); if (S.kind) p.set('kind', S.kind);
    try {
      const d = await api('/api/refs?' + p); if (seq !== S.seq) return;
      S.data = d; S.items = d.items || []; S.loadErr = null; S.via ||= 'direct';   // hot-link first; a preview that does not start falls back to the app proxy for the session
    } catch (e) { if (seq !== S.seq) return; S.loadErr = e.message; }
    if (!keep) S.shown = PAGE;
    draw(); watch();
  }
  // while the server syncs: poll the progress, then reload the cards once
  function watch() {
    const busy = !!S.data?.syncing;
    if (busy && !S.poll) S.poll = setInterval(async () => {
      if (view.hidden) return;
      const st = await api('/api/refs/status').catch(() => null); if (!st) return;
      if (S.data) { S.data.syncing = st.syncing; S.data.details = st.details; }
      if (!st.syncing) { clearInterval(S.poll); S.poll = null; load(true); } else if (!S.items.length && st.total) load(true); else drawStatus();
    }, 2000);
    if (!busy && S.poll) { clearInterval(S.poll); S.poll = null; }
  }
  async function refresh() {
    const b = q('#refsRefresh'); b.disabled = true; b.textContent = t('refs.refresh.busy');
    try { const r = await api('/api/refs/sync', { method: 'POST' }); if (S.data) S.data.syncing = r.syncing || { done: 0, total: 0 }; S.loadErr = null; }
    catch (e) { S.loadErr = e.message; }
    draw(); watch();
  }

  // ─── drawing ─────────────────────────────────────────────────────
  function drawStatus() {
    const d = S.data, el = q('#refsStatus'), b = q('#refsRefresh'); if (!el) return;
    const sy = d?.syncing;
    el.textContent = !d ? '' : sy ? (sy.total ? t('refs.status.sync', { done: sy.done, total: sy.total }) : t('refs.status.start'))
      : d.syncedAt ? t('refs.status.ok', { ago: ago(d.syncedAt), n: d.all }) + (d.newCount ? t('refs.status.new', { n: d.newCount }) : '') + (d.total !== d.all ? t('refs.status.shown', { n: d.total }) : '') + (d.details ? t('refs.status.prompts', d.details) : '')
      : t('refs.status.never');
    b.disabled = !!sy || !!d?.disabled; b.textContent = t(sy ? 'refs.refresh.busy' : 'refs.refresh');
  }
  function drawCats() {
    const cats = S.data?.categories || [], all = S.data?.all || 0;
    q('#refsCats').innerHTML = cats.length ? [{ id: '', label: t('refs.cat.all'), count: all }, ...cats].map(c => `<button type="button" class="chip refs-cat" role="radio" data-tag="${h(c.id)}" aria-checked="${S.tag === c.id}">${h(c.id ? tagLabel(c.id, c.label) : c.label)} <small>${+c.count}</small></button>`).join('') : '';
  }
  function drawNote() {
    const d = S.data, box = q('#refsNote'), site = `<a href="https://prompt-motion.com/" target="_blank" rel="noopener">${h(t('refs.err.site'))}</a>`;
    const why = e => e.code === 'offline' ? t('refs.err.offline') : e.code === 'shape' ? t('refs.err.shape') : t('refs.err.other', { msg: e.message || e.code });
    if (S.loadErr && !d) return void (box.innerHTML = `<div class="card empty"><p class="err">${h(t('refs.err.load', { msg: S.loadErr }))}</p></div>`);
    if (!d) return void (box.innerHTML = '');
    if (d.disabled) return void (box.innerHTML = `<div class="card empty"><h3>${h(t('refs.off.h'))}</h3><p>${h(t('refs.off.p'))}</p></div>`);
    if (!d.all) return void (box.innerHTML = d.syncing ? `<div class="wait">${tvSvg()}<div><h3>${h(t('refs.first.h'))}</h3><p>${h(t('refs.first.p'))}</p></div></div>`
      : d.error ? `<div class="card empty"><h3>${h(t('refs.empty.h'))}</h3><p class="err">${h(why(d.error))}</p><p>${site}</p></div>`
      : `<div class="card empty"><h3>${h(t('refs.empty.h'))}</h3><p>${h(t('refs.empty.p'))}</p></div>`);
    box.innerHTML = (d.error ? `<div class="notice">${h(why(d.error))} ${d.syncedAt ? h(t('refs.err.cached', { ago: ago(d.syncedAt) })) : ''} ${d.error.code === 'shape' ? site : ''}</div>` : '')
      + (S.loadErr ? `<div class="notice">${h(t('refs.err.load', { msg: S.loadErr }))}</div>` : '')
      + (!S.items.length ? `<div class="card empty"><h3>${h(t('refs.none.h'))}</h3><p>${h(t('refs.none.p'))}</p><button type="button" class="btn" data-reset>${h(t('refs.reset'))}</button></div>` : '');
  }
  const noimg = it => `<span class="refs-noimg" aria-hidden="true">${h((it.author || it.title || '?').slice(0, 1).toUpperCase())}</span>`;
  function cardHtml(it) {
    const title = it.title || t('refs.untitled');
    return `<button type="button" class="mcard refs-card" data-slug="${h(it.slug)}" aria-label="${h(t('refs.card.aria', { title, author: it.author }))}">
      <span class="refs-media">${safe(it.poster) ? `<img src="${h(safe(it.poster))}" alt="" loading="lazy" decoding="async">` : noimg(it)}${it.isNew ? `<span class="refs-new">${h(t('refs.new'))}</span>` : ''}</span>
      <b>${h(title)}</b><small>@${h(it.author)}</small>
      <span class="refs-chips"><span class="chip refs-kind ${it.kind === 'skill' ? 'skill' : 'prompt'}">${h(kindLabel(it.kind))}</span>${(it.tags || []).slice(0, 3).map(g => `<span class="refs-tag">${h(tagLabel(g))}</span>`).join('')}</span></button>`;
  }
  function drawGrid(from = 0) {
    const grid = q('#refsGrid'), list = S.items.slice(from, S.shown);
    if (from) grid.insertAdjacentHTML('beforeend', list.map(cardHtml).join('')); else { stopPreview(); grid.innerHTML = list.map(cardHtml).join(''); }
    const left = S.items.length - S.shown; q('#refsMoreBox').hidden = left <= 0;
    if (left > 0) q('#refsMore').textContent = t('refs.more', { n: Math.min(PAGE, left) });
  }
  function draw() { if (!S.built) build(); drawStatus(); drawCats(); drawNote(); drawGrid(); }
  function posterFailed(img) {   // the CDN did not give the poster: try our cached copy once, then a letter
    const card = img.closest('.refs-card'), it = card && S.items.find(x => x.slug === card.dataset.slug);
    if (it && !img.dataset.retry) { img.dataset.retry = '1'; img.src = `/api/refs/${encodeURIComponent(it.slug)}/poster`; return; }
    img.insertAdjacentHTML('afterend', noimg(it || {})); img.remove();
  }

  // ─── hover / focus preview: one muted looping <video> at a time, made on demand ─────────
  function startPreview(card) {
    stopPreview(); if (S.paused || reduced.matches || q('#refsDlg').open) return;
    const it = S.items.find(x => x.slug === card.dataset.slug); if (!it || !(it.preview || it.video)) return;
    S.hover = card;
    S.hoverT = setTimeout(() => {
      const v = document.createElement('video'), box = card.querySelector('.refs-media'); if (!box) return;
      Object.assign(v, { muted: true, loop: true, playsInline: true, preload: 'auto', disablePictureInPicture: true }); v.tabIndex = -1; v.setAttribute('aria-hidden', 'true'); v.className = 'refs-pv';
      const go = () => { v.src = src(it, 'preview'); v.play().catch(() => {}); };
      const fall = () => { if (S.via === 'direct' && S.hover === card) { S.via = 'proxy'; go(); } };   // the browser cannot stream from the CDN: go through the app
      v.addEventListener('playing', () => { clearTimeout(S.hoverT); v.classList.add('on'); });
      v.addEventListener('error', fall);
      box.appendChild(v); go(); S.hoverT = setTimeout(fall, 5000);
    }, 180);
  }
  function stopPreview(card) {
    if (card && card !== S.hover) return;
    clearTimeout(S.hoverT); const v = S.hover?.querySelector('.refs-pv'); S.hover = null;
    if (v) { v.pause(); v.removeAttribute('src'); v.load(); v.remove(); }
  }

  // ─── detail dialog ───────────────────────────────────────────────
  const refOf = (it, keep) => ({ id: it.slug, title: it.title || '', author: it.author || '', url: it.url, poster: it.poster || '', tags: it.tags || [], prompt: S.open?.detail?.prompt || '', kind: it.kind === 'skill' ? 'skill' : 'prompt', keep });
  const keepDefault = () => KEEP.filter(k => k[1]).map(k => t('refs.keep.' + k[0])).join(', ');
  function openItem(slug, from) {
    const it = S.items.find(x => x.slug === slug); if (!it) return;
    stopPreview(); const dlg = q('#refsDlg'), tall = it.height > it.width;
    S.open = { it, detail: null, from };
    dlg.innerHTML = `<div class="dlg refs-dlgin${tall ? ' tall' : ''}">
      <div class="refs-player">${it.video ? `<video controls playsinline loop preload="metadata"${safe(it.poster) ? ` poster="${h(safe(it.poster))}"` : ''}></video>` : safe(it.poster) ? `<img src="${h(safe(it.poster))}" alt="">` : noimg(it)}<p class="hint refs-vmsg" hidden></p></div>
      <div class="refs-info">
        <h3 id="refsDlgTitle">${h(it.title || t('refs.untitled'))}</h3>
        <p class="refs-by">${h(t('refs.d.by'))}: <b>@${h(it.author)}</b><span data-name></span> · <a href="${h(safe(it.url))}" target="_blank" rel="noopener">${h(t('refs.d.open'))}</a><span data-post></span></p>
        <p class="refs-chips"><span class="chip refs-kind ${it.kind === 'skill' ? 'skill' : 'prompt'}">${h(kindLabel(it.kind))}</span>${it.isNew ? `<span class="chip refs-newchip">${h(t('refs.new'))}</span>` : ''}${(it.tags || []).map(g => `<span class="chip">${h(tagLabel(g))}</span>`).join('')}<span class="meta" data-model></span></p>
        <div class="refs-prompt"><div class="row"><b>${h(t(it.kind === 'skill' ? 'refs.d.skill' : 'refs.d.prompt'))}</b><button type="button" class="btn refs-copy" data-act="copy" hidden>${h(t('refs.d.copy'))}</button></div>
          <div class="refs-ptext" data-prompt><p class="meta">${h(t('refs.d.loading'))}</p></div></div>
        <fieldset class="refs-keep" data-keep hidden><legend>${h(t('refs.keep.h'))}</legend>
          ${KEEP.map(([k, on]) => `<label class="check"><input type="checkbox" value="${k}"${on ? ' checked' : ''}> <span>${h(t('refs.keep.' + k))}${k === 'colour' ? ` <small class="meta">(${h(t('refs.keep.colour.hint'))})</small>` : ''}</span></label>`).join('')}
          <label class="field"><span>${h(t('refs.keep.more'))}</span><input type="text" maxlength="300" data-more placeholder="${h(t('refs.keep.more.ph'))}"></label>
        </fieldset>
        <p class="formmsg" data-msg role="status"></p>
        <div class="refs-actions"><button type="button" class="btn primary" data-act="use">${h(t('refs.d.use'))}</button><button type="button" class="btn" data-act="like">${h(t('refs.d.like'))}</button>
          <button type="button" class="btn" data-act="back" hidden>${h(t('refs.keep.back'))}</button><button type="button" class="btn" data-act="close">${h(t('refs.d.close'))}</button></div>
      </div></div>`;
    dlg.querySelectorAll('[data-act]').forEach(b => b.addEventListener('click', () => act(b.dataset.act)));
    const v = dlg.querySelector('video');
    if (v) {
      const fail = () => { if (S.via === 'direct') { S.via = 'proxy'; play(); } else { const m = dlg.querySelector('.refs-vmsg'); m.textContent = t('refs.d.novideo'); m.hidden = false; } };
      const play = () => { v.src = src(it, 'video'); if (!reduced.matches) v.play().catch(() => {}); clearTimeout(S.open.vT); if (S.via === 'direct') S.open.vT = setTimeout(() => { if (v.readyState < 2) fail(); }, 6000); };
      v.addEventListener('error', fail); v.muted = true; play();
    }
    dlg.showModal();
    api('/api/refs/' + encodeURIComponent(slug)).then(d => d, e => ({ prompt: null, promptCode: 'unavailable', error: e.message })).then(d => { if (S.open?.it === it) { S.open.detail = d; drawDetail(); } });
  }
  function drawDetail() {
    const dlg = q('#refsDlg'), d = S.open.detail, box = dlg.querySelector('[data-prompt]'); if (!box) return;
    if (d.prompt) { box.innerHTML = '<pre tabindex="0"></pre>'; box.firstChild.textContent = d.prompt; }
    else box.innerHTML = `<p class="meta">${h(I18N.en['refs.d.none.' + d.promptCode] ? t('refs.d.none.' + d.promptCode) : d.promptNote || t('refs.d.none.unavailable'))}</p>`;
    dlg.querySelector('[data-act=copy]').hidden = !d.prompt;
    if (d.authorName && d.authorName !== S.open.it.author) dlg.querySelector('[data-name]').textContent = ` (${d.authorName})`;
    if (safe(d.post)) dlg.querySelector('[data-post]').innerHTML = ` · <a href="${h(safe(d.post))}" target="_blank" rel="noopener">${h(t('refs.d.post'))}</a>`;
    if (d.model) dlg.querySelector('[data-model]').textContent = ' ' + t('refs.d.model', { m: d.model });
  }
  async function act(a) {
    const dlg = q('#refsDlg'), o = S.open; if (!o) return;
    const keepBox = dlg.querySelector('[data-keep]'), msg = dlg.querySelector('[data-msg]'), use = dlg.querySelector('[data-act=use]');
    const asking = on => { keepBox.hidden = !on; dlg.querySelector('.refs-prompt').hidden = on; dlg.querySelector('[data-act=like]').hidden = on; dlg.querySelector('[data-act=back]').hidden = !on; use.textContent = t(on ? 'refs.keep.add' : 'refs.d.use'); msg.textContent = ''; msg.className = 'formmsg'; };
    if (a === 'close') return dlg.close();
    if (a === 'back') return asking(false);
    if (a === 'copy') {
      const b = dlg.querySelector('[data-act=copy]'), text = o.detail?.prompt || '';
      try { await navigator.clipboard.writeText(text); } catch { const ta = document.createElement('textarea'); ta.value = text; dlg.appendChild(ta); ta.select(); try { document.execCommand('copy'); } catch {} ta.remove(); }
      b.textContent = t('refs.d.copied'); setTimeout(() => { if (b.isConnected) b.textContent = t('refs.d.copy'); }, 1600); return;
    }
    if (a === 'use' && keepBox.hidden) { asking(true); keepBox.querySelector('input').focus(); return; }
    let ref;
    if (a === 'use') {
      const picked = [...keepBox.querySelectorAll('input[type=checkbox]:checked')].map(i => t('refs.keep.' + i.value)), more = keepBox.querySelector('[data-more]').value.trim();
      if (!picked.length && !more) { msg.textContent = t('refs.keep.none'); msg.className = 'formmsg err'; return; }
      ref = refOf(o.it, [...picked, more].filter(Boolean).join(', '));
    } else ref = refOf(o.it, keepDefault());
    dlg.close(); o.from = null;
    if (a === 'use') TVH.emit('ref:use', ref); else TVH.emit('plan:idea', { idea: '', references: [ref] });
    setView('plan'); toast(t(a === 'use' ? 'refs.toast.use' : 'refs.toast.like', { title: ref.title || t('refs.untitled'), author: ref.author }));
  }
  function closed() {
    const dlg = q('#refsDlg'), v = dlg.querySelector('video'), o = S.open; S.open = null;
    if (o) clearTimeout(o.vT); if (v) { v.pause(); v.removeAttribute('src'); v.load(); }
    dlg.innerHTML = ''; if (o?.from?.isConnected) o.from.focus();
  }
  function toast(text) {
    document.querySelector('.refs-toast')?.remove();
    const el = document.createElement('div'); el.className = 'refs-toast'; el.setAttribute('role', 'status'); el.textContent = text;
    document.body.appendChild(el); setTimeout(() => el.remove(), 4500);
  }

  // ─── nav counter: new since the tab was last opened ─────────────
  async function count() {
    if (!view.hidden) return;
    const seen = LS.get('refs.seen', null), d = await api('/api/refs?limit=0' + (seen ? '&since=' + encodeURIComponent(seen) : '')).catch(() => null);
    const el = $('#refsCount'); if (el && d && view.hidden) el.textContent = d.newCount || '';
  }

  TVH.view('refs', { show() {
    LS.set('refs.seen', new Date().toISOString()); const el = $('#refsCount'); if (el) el.textContent = '';
    if (!S.built) build();
    load(!!S.data);
  } });
  TVH.on('ui:lang', () => { if (!S.built) return; const dlg = q('#refsDlg'); if (dlg?.open) dlg.close(); build(); if (S.data) draw(); });
  count(); setInterval(count, 10 * 60000);
  setInterval(() => { if (S.built && !view.hidden) drawStatus(); }, 60000);
})();
