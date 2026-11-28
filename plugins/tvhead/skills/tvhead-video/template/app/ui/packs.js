// Style packs tab: saved production recipes (look, format, length, narration, music, arc, captions, library cards, standing notes,
// motion references). "Use" hands a pack to the Plan tab (TVH 'pack:apply'); the editor creates and edits packs; a finished job
// can be saved as a pack from its detail card. Server side: app/packs.mjs (/api/packs*).
Object.assign(I18N.ru, {
  'packs.h': 'Пакеты стиля', 'packs.lead': 'Пакет хранит весь рецепт ролика: вид, формат, длину, голос, музыку, героев и правила. Нажми «Взять», и новый ролик серии соберётся в том же стиле.',
  'packs.capture': 'Сохранить текущий план как пакет', 'packs.import': 'Импорт из файла', 'packs.import.aria': 'Файл пакета (.json)',
  'packs.loading': 'Загружаю пакеты…', 'packs.load.err': 'Не получилось загрузить пакеты: {e}. Проверь, что приложение запущено, и открой вкладку ещё раз.',
  'packs.empty.h': 'Пакетов пока нет', 'packs.empty.p': 'Собери первый в форме слева: выбери вид, формат и героев, запиши правила серии. Или настрой ролик во вкладке «План» и нажми «Сохранить текущий план как пакет».',
  'packs.builtin': 'встроенный', 'packs.use': 'Взять', 'packs.edit': 'Изменить', 'packs.dup': 'Копия', 'packs.export': 'Экспорт', 'packs.del': 'Удалить',
  'packs.del.confirm': 'Удалить пакет «{t}»? Уже сделанные ролики не пострадают.', 'packs.copy': '{t} (копия)',
  'packs.missing': 'Карточек больше нет в библиотеке: {n}', 'packs.cast.aria': 'Карточки в пакете', 'packs.refs.n': 'референсы: {n}', 'packs.cap.on': 'субтитры',
  'packs.m.auto': 'музыка: авто', 'packs.m.none': 'без музыки',
  'packs.ed.new': 'Новый пакет', 'packs.ed.edit': 'Правка пакета', 'packs.ed.capture': 'Пакет из текущего плана', 'packs.ed.toggle': 'Собрать новый пакет',
  'packs.f.title': 'Название', 'packs.f.title.ph': 'Например: Гаражная бизнес-математика', 'packs.f.desc': 'Коротко о серии', 'packs.f.desc.ph': 'Для чего этот пакет и чем ролики серии похожи друг на друга',
  'packs.f.look': 'Вид', 'packs.f.look.motion': 'Этот вид всегда вертикальный и с одним языком озвучки.', 'packs.f.format': 'Формат', 'packs.f.duration': 'Длительность:',
  'packs.f.lang': 'Язык озвучки', 'packs.f.both': 'RU + EN', 'packs.f.voices': 'Голоса', 'packs.f.voice.ph': 'ID голоса Fish, можно оставить пустым', 'packs.f.voice.aria': 'ID голоса Fish, {l}',
  'packs.f.music': 'Музыка', 'packs.f.music.auto': 'Авто: по виду', 'packs.f.music.none': 'Без музыки', 'packs.f.arc': 'Сюжет', 'packs.f.captions': 'Субтитры в кадре',
  'packs.f.lib': 'Карточки из библиотеки', 'packs.f.lib.empty': 'В библиотеке пока пусто.', 'packs.f.lib.go': 'Добавить героев и места', 'packs.f.lib.max': 'В пакет помещается до 12 карточек.',
  'packs.f.cast': 'Кто герои', 'packs.f.cast.ph': 'Постоянные герои серии и их характер', 'packs.f.world': 'Где всё происходит', 'packs.f.world.ph': 'Постоянные места и детали мира',
  'packs.f.notes': 'Правила серии', 'packs.f.notes.ph': 'Тон, темп, что обязательно и чего нельзя: хук в первые 3 секунды, одна мысль на сцену, цифры только с источником…',
  'packs.f.notes.hint': 'Эти заметки попадают в каждый ролик, сделанный по пакету.',
  'packs.f.refs': 'Моушн-референсы', 'packs.f.refs.rm': 'Убрать референс «{t}»', 'packs.f.refs.untitled': 'без названия',
  'packs.save': 'Сохранить пакет', 'packs.save.new': 'Создать пакет', 'packs.saving': 'Сохраняю…', 'packs.cancel': 'Отмена', 'packs.reset': 'Очистить',
  'packs.saved': 'Пакет «{t}» сохранён.', 'packs.deleted': 'Пакет удалён.', 'packs.duped': 'Копия готова: «{t}».', 'packs.imported': 'Пакет «{t}» добавлен из файла.',
  'packs.captured': 'Настройки подставлены в форму. Дай пакету название и сохрани.', 'packs.need.title': 'Дай пакету название.',
  'packs.import.bad': 'Это не файл пакета: нужен JSON, выгруженный кнопкой «Экспорт».', 'packs.import.big': 'Файл больше 2 МБ, это не пакет.', 'packs.err': 'Не получилось: {e}',
  'packs.fj.btn': 'Сохранить как пакет', 'packs.fj.label': 'Название пакета', 'packs.fj.save': 'Сохранить', 'packs.fj.saving': 'Сохраняю…', 'packs.fj.cancel': 'Отмена',
  'packs.fj.hint': 'Рецепт этого ролика: вид, формат, голос, музыка, герои и заметки. Тема в пакет не попадает.', 'packs.fj.saved': 'Пакет «{t}» сохранён.', 'packs.fj.open': 'Открыть пакеты',
});
Object.assign(I18N.en, {
  'packs.h': 'Style packs', 'packs.lead': 'A pack keeps the whole recipe of a video: look, format, length, voice, music, cast and rules. Press “Use” and the next video of the series is made in the same style.',
  'packs.capture': 'Save current plan as a pack', 'packs.import': 'Import from file', 'packs.import.aria': 'Pack file (.json)',
  'packs.loading': 'Loading packs…', 'packs.load.err': 'Could not load the packs: {e}. Check that the app is running and open the tab again.',
  'packs.empty.h': 'No packs yet', 'packs.empty.p': 'Build the first one in the form on the left: pick a look, a format and the cast, write down the rules of the series. Or set up a video in the Plan tab and press “Save current plan as a pack”.',
  'packs.builtin': 'built-in', 'packs.use': 'Use', 'packs.edit': 'Edit', 'packs.dup': 'Duplicate', 'packs.export': 'Export', 'packs.del': 'Delete',
  'packs.del.confirm': 'Delete the pack “{t}”? Videos already made stay as they are.', 'packs.copy': '{t} (copy)',
  'packs.missing': 'Cards no longer in the library: {n}', 'packs.cast.aria': 'Cards in the pack', 'packs.refs.n': 'references: {n}', 'packs.cap.on': 'captions',
  'packs.m.auto': 'music: auto', 'packs.m.none': 'no music',
  'packs.ed.new': 'New pack', 'packs.ed.edit': 'Edit pack', 'packs.ed.capture': 'Pack from the current plan', 'packs.ed.toggle': 'Build a new pack',
  'packs.f.title': 'Name', 'packs.f.title.ph': 'For example: Garage business math', 'packs.f.desc': 'About the series', 'packs.f.desc.ph': 'What this pack is for and what the videos have in common',
  'packs.f.look': 'Look', 'packs.f.look.motion': 'This look is always vertical with one narration language.', 'packs.f.format': 'Format', 'packs.f.duration': 'Length:',
  'packs.f.lang': 'Narration language', 'packs.f.both': 'RU + EN', 'packs.f.voices': 'Voices', 'packs.f.voice.ph': 'Fish voice id, may stay empty', 'packs.f.voice.aria': 'Fish voice id, {l}',
  'packs.f.music': 'Music', 'packs.f.music.auto': 'Auto: by look', 'packs.f.music.none': 'No music', 'packs.f.arc': 'Story arc', 'packs.f.captions': 'Captions in the frame',
  'packs.f.lib': 'Library cards', 'packs.f.lib.empty': 'The library is empty.', 'packs.f.lib.go': 'Add characters and places', 'packs.f.lib.max': 'A pack holds up to 12 cards.',
  'packs.f.cast': 'Cast', 'packs.f.cast.ph': 'The recurring characters and what they are like', 'packs.f.world': 'World', 'packs.f.world.ph': 'The recurring places and details',
  'packs.f.notes': 'Rules of the series', 'packs.f.notes.ph': 'Tone, pacing, musts and must-nots: hook in the first 3 seconds, one idea per scene, numbers only with a source…',
  'packs.f.notes.hint': 'These notes go into every video made with the pack.',
  'packs.f.refs': 'Motion references', 'packs.f.refs.rm': 'Remove the reference “{t}”', 'packs.f.refs.untitled': 'untitled',
  'packs.save': 'Save pack', 'packs.save.new': 'Create pack', 'packs.saving': 'Saving…', 'packs.cancel': 'Cancel', 'packs.reset': 'Clear',
  'packs.saved': 'Pack “{t}” saved.', 'packs.deleted': 'Pack deleted.', 'packs.duped': 'Copy ready: “{t}”.', 'packs.imported': 'Pack “{t}” added from the file.',
  'packs.captured': 'The settings are in the form. Name the pack and save it.', 'packs.need.title': 'Give the pack a name.',
  'packs.import.bad': 'This is not a pack file: it must be the JSON saved with “Export”.', 'packs.import.big': 'The file is over 2 MB, this is not a pack.', 'packs.err': 'That did not work: {e}',
  'packs.fj.btn': 'Save as pack', 'packs.fj.label': 'Pack name', 'packs.fj.save': 'Save', 'packs.fj.saving': 'Saving…', 'packs.fj.cancel': 'Cancel',
  'packs.fj.hint': 'The recipe of this video: look, format, voice, music, cast and notes. The topic is not saved.', 'packs.fj.saved': 'Pack “{t}” saved.', 'packs.fj.open': 'Open packs',
});

(() => {
  const view = $('#packsView');
  const KINDS = ['character', 'world', 'style', 'idea'];
  const P = { packs: null, error: '', looks: [], music: [], library: [], draft: null, open: false, busy: false, msg: '', bad: false, edMsg: '', edBad: false };
  const tr = (key, fallback) => I18N.en[key] ? t(key) : fallback;
  const lookInfo = id => P.looks.find(l => l.id === id);
  const lookName = (id, label) => tr('look.' + id, String(label || id).split(' — ')[0]);
  const motion = id => lookInfo(id)?.family === 'motion' || /^motion-/.test(id);
  const kindName = k => tr('kind.' + k, k);
  const musicName = m => m === 'auto' ? t('packs.f.music.auto') : m === 'none' ? t('packs.f.music.none') : tr('music.' + m, m);

  const blank = () => ({ id: null, captured: false, title: '', description: '', look: 'doodle', theme: null, format: '16:9', duration: 60, lang: UI === 'ru' ? 'ru' : 'en', voices: {}, music: 'auto', arc: 'auto',
    captions: true, library: new Set(), castIdeas: '', worldIdeas: '', notes: '', references: [] });
  // pack-like fields (from the server, the Plan tab or the brief form) → editor draft
  function toDraft(f = {}, id = null) {
    const d = blank(), ls = Array.isArray(f.languages) ? f.languages.filter(l => l === 'ru' || l === 'en') : [];
    for (const k of ['title', 'description', 'castIdeas', 'worldIdeas', 'notes']) if (f[k] != null) d[k] = String(f[k]);
    if (f.look) d.look = String(f.look);
    d.theme = f.theme || null; d.format = f.format === '9:16' ? '9:16' : '16:9';
    if (+f.duration) d.duration = Math.min(300, Math.max(15, Math.round(+f.duration)));
    if (ls.length) d.lang = ls.includes('ru') && ls.includes('en') ? 'both' : ls[0];
    d.voices = { ...(f.voices && typeof f.voices === 'object' ? f.voices : {}) };
    if (f.music) d.music = String(f.music);
    if (['heartbeat', 'payoff'].includes(f.arc)) d.arc = f.arc;
    if (f.captions != null) d.captions = !!f.captions;
    d.library = new Set((Array.isArray(f.library) ? f.library : []).map(String).slice(0, 12));
    d.references = (Array.isArray(f.references) ? f.references : []).filter(r => r && typeof r === 'object').slice(0, 8);
    d.id = id; fit(d);
    return d;
  }
  function fit(d) { if (motion(d.look)) { d.format = '9:16'; if (d.lang === 'both') d.lang = UI === 'ru' ? 'ru' : 'en'; } }
  const payload = d => ({ title: d.title.trim(), description: d.description, look: d.look, theme: d.theme, format: d.format, duration: d.duration, languages: d.lang === 'both' ? ['ru', 'en'] : [d.lang],
    voices: d.voices, music: d.music, arc: d.arc, captions: d.captions, library: [...d.library], castIdeas: d.castIdeas, worldIdeas: d.worldIdeas, notes: d.notes, references: d.references });

  // ─── data ───────────────────────────────────────────────────────
  const setCount = () => { const c = $('#packsCount'); if (c) c.textContent = P.packs?.length ? P.packs.length : ''; };
  async function loadPacks() {
    try { P.packs = await api('/api/packs'); P.error = ''; } catch (e) { P.packs = P.packs || []; P.error = e.message; }
    setCount(); drawGrid();
  }
  async function loadAll() {
    const [looks, lib] = await Promise.all([P.looks.length ? null : api('/api/looks').catch(() => null), api('/api/library').catch(() => null)]);
    if (looks) { P.looks = looks.looks || []; P.music = looks.music || []; }
    const libChanged = lib && JSON.stringify(lib.map(c => c.id)) !== JSON.stringify(P.library.map(c => c.id));
    if (lib) P.library = lib;
    if (looks || libChanged) { collect(); drawEditor(); }
    await loadPacks();
  }
  function say(text, bad = false) { P.msg = text; P.bad = bad; const m = view.querySelector('#packsMsg'); if (m) { m.textContent = text; m.className = 'formmsg' + (bad ? ' err' : ''); } }
  function sayEd(text, bad = false) { P.edMsg = text; P.edBad = bad; const m = view.querySelector('#packsEdMsg'); if (m) { m.textContent = text; m.className = 'formmsg' + (bad ? ' err' : ''); } }

  // ─── layout ─────────────────────────────────────────────────────
  function build() {
    P.draft ||= blank();
    view.innerHTML = `<div class="packs-cols">
      <section class="card packs-editor" id="packsEditor" aria-labelledby="packsEdH"></section>
      <section class="packs-main" aria-labelledby="packsH">
        <div class="packs-head"><div><h2 id="packsH">${h(t('packs.h'))}</h2><p class="packs-lead">${h(t('packs.lead'))}</p></div>
          <div class="packs-tools"><button type="button" class="btn" id="packsCapture">${h(t('packs.capture'))}</button>
            <button type="button" class="btn" id="packsImportBtn">${h(t('packs.import'))}</button>
            <input type="file" id="packsImport" accept=".json,application/json" hidden aria-label="${h(t('packs.import.aria'))}"></div></div>
        <p class="formmsg${P.bad ? ' err' : ''}" id="packsMsg" role="status">${h(P.msg)}</p>
        <div class="packs-grid" id="packsGrid"></div>
      </section></div>`;
    view.querySelector('#packsCapture').addEventListener('click', capture);
    const inp = view.querySelector('#packsImport');
    view.querySelector('#packsImportBtn').addEventListener('click', () => inp.click());
    inp.addEventListener('change', () => { const f = inp.files[0]; inp.value = ''; if (f) importFile(f); });
    view.querySelector('#packsGrid').addEventListener('click', onGridClick);
    drawEditor(); drawGrid();
  }

  // ─── grid ───────────────────────────────────────────────────────
  function cardHtml(p) {
    const chips = [lookName(p.look, p.lookLabel), p.format, `${p.duration} ${t('sec')}`, (p.languages || []).join(' + ').toUpperCase(),
      p.music === 'auto' ? t('packs.m.auto') : p.music === 'none' ? t('packs.m.none') : tr('music.' + p.music, p.music),
      p.captions ? t('packs.cap.on') : '', p.references?.length ? t('packs.refs.n', { n: p.references.length }) : ''].filter(Boolean);
    const items = p.libraryItems || [];
    return `<article class="packs-card" data-id="${h(p.id)}">
      <div class="packs-cover">${p.cover ? `<img src="${h(p.cover)}" alt="" loading="lazy">` : `<div class="packs-noimg">${h((p.title || '?').slice(0, 1))}</div>`}${p.builtin ? `<span class="packs-mark">${h(t('packs.builtin'))}</span>` : ''}</div>
      <div class="packs-body"><h3>${h(p.title)}</h3>${p.description ? `<p class="packs-desc">${h(p.description)}</p>` : ''}
        <div class="packs-chips">${chips.map(c => `<span class="chip">${h(c)}</span>`).join('')}</div>
        ${items.length ? `<ul class="packs-cast" aria-label="${h(t('packs.cast.aria'))}">${items.map(it => `<li class="packs-k-${h(it.kind)}" title="${h(kindName(it.kind))}">${it.image ? `<img src="${h(it.image)}" alt="" loading="lazy">` : `<span class="packs-av">${h((it.title || '?').slice(0, 1))}</span>`}<span>${h(it.title || kindName(it.kind))}</span></li>`).join('')}</ul>` : ''}
        ${p.missing ? `<p class="hint">${h(t('packs.missing', { n: p.missing }))}</p>` : ''}
        <div class="packs-actions"><button type="button" class="btn primary" data-act="use">${h(t('packs.use'))}</button>
          <button type="button" class="btn" data-act="edit">${h(t('packs.edit'))}</button>
          <button type="button" class="btn" data-act="dup">${h(t('packs.dup'))}</button>
          <a class="btn" href="/api/packs/${h(p.id)}/export" download="${h(p.id)}.json">${h(t('packs.export'))}</a>
          <button type="button" class="btn packs-danger" data-act="del">${h(t('packs.del'))}</button></div>
      </div></article>`;
  }
  function drawGrid() {
    const g = view.querySelector('#packsGrid'); if (!g) return;
    g.setAttribute('aria-busy', String(P.packs == null));
    g.innerHTML = P.packs == null ? `<p class="meta">${h(t('packs.loading'))}</p>`
      : P.error ? `<div class="card empty"><p class="err">${h(t('packs.load.err', { e: P.error }))}</p></div>`
      : P.packs.length ? P.packs.map(cardHtml).join('')
      : `<div class="card empty"><h3>${h(t('packs.empty.h'))}</h3><p>${h(t('packs.empty.p'))}</p></div>`;
  }
  async function onGridClick(e) {
    const b = e.target.closest('[data-act]'); if (!b || b.disabled) return;
    const id = b.closest('[data-id]').dataset.id, p = P.packs.find(x => x.id === id); if (!p) return;
    const act = b.dataset.act;
    if (act === 'use') { TVH.emit('pack:apply', p); setView('plan'); return; }
    if (act === 'edit') return openEditor(toDraft(p, p.id));
    if (act === 'del' && !confirm(t('packs.del.confirm', { t: p.title }))) return;
    b.disabled = true;
    try {
      if (act === 'dup') { const c = await api(`/api/packs/${id}/duplicate`, { method: 'POST', body: { title: t('packs.copy', { t: p.title }).slice(0, 120) } }); say(t('packs.duped', { t: c.title })); }
      if (act === 'del') { await api(`/api/packs/${id}/delete`, { method: 'POST' }); if (P.draft?.id === id) { P.draft = blank(); P.open = false; sayEd(''); drawEditor(); } say(t('packs.deleted')); }
    } catch (err) { say(t('packs.err', { e: err.message }), true); }
    await loadPacks();
  }
  async function importFile(f) {
    if (f.size > 2 * 1048576) return say(t('packs.import.big'), true);
    let pack; try { pack = JSON.parse(await f.text()); } catch { return say(t('packs.import.bad'), true); }
    try { const p = await api('/api/packs/import', { method: 'POST', body: { pack } }); say(t('packs.imported', { t: p.title })); await loadPacks(); }
    catch (err) { say(/not a style pack/.test(err.message) ? t('packs.import.bad') : t('packs.err', { e: err.message }), true); }
  }

  // ─── editor ─────────────────────────────────────────────────────
  function openEditor(d, msg = '') {
    P.draft = d; P.open = true; drawEditor(); sayEd(msg);
    const ed = view.querySelector('#packsEditor');
    ed.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    ed.querySelector('[name=title]')?.focus({ preventScroll: true });
  }
  function capture() {
    let got = null;
    TVH.emit('pack:capture', { reply(f) { if (f && typeof f === 'object') got = f; } });
    if (!got) got = fromBrief();
    const d = toDraft({ ...got, title: got.title || '' }); d.captured = true;
    setView('packs'); openEditor(d, t('packs.captured'));
  }
  // nobody answered 'pack:capture': take the Studio brief form as it stands
  function fromBrief() {
    const f = $('#briefForm'), val = n => f?.elements[n]?.value || '';
    return { look: state.look, theme: state.theme && state.theme !== 'reference' ? state.theme : null, format: state.format, music: state.music, languages: state.lang === 'both' ? ['ru', 'en'] : [state.lang],
      library: [...state.picked], duration: +val('duration') || 60, arc: val('arc') || 'auto', captions: !!f?.elements.captions?.checked, castIdeas: val('castIdeas'), worldIdeas: val('worldIdeas'), notes: val('notes'),
      voices: LS.get('voices', {}) };
  }
  // form → draft (before any redraw, so typed text survives)
  function collect() {
    const f = view.querySelector('#packsForm'), d = P.draft; if (!f || !d) return;
    for (const k of ['title', 'description', 'castIdeas', 'worldIdeas', 'notes']) d[k] = f.elements[k].value;
    d.duration = +f.elements.duration.value || 60; d.music = f.elements.music.value; d.arc = f.elements.arc.value; d.captions = f.elements.captions.checked;
    f.querySelectorAll('[data-pv]').forEach(i => { const v = i.value.trim(); if (v) d.voices[i.dataset.pv] = v; else delete d.voices[i.dataset.pv]; });
  }
  function drawEditor() {
    const ed = view.querySelector('#packsEditor'); if (!ed) return;
    const d = P.draft ||= blank();
    const lookCard = l => `<button type="button" class="look" role="radio" data-plook="${h(l.id)}" aria-checked="false"><img src="/ui/look-${h(l.id)}.jpg" alt="" loading="lazy">
      ${l.family === 'motion' ? '<span class="badge">9:16</span>' : ''}<b>${h(lookName(l.id, l.label))}</b></button>`;
    const group = (fam, key) => { const ls = P.looks.filter(l => (l.family || 'tvhead') === fam); return ls.length ? `<h4 class="lookgroup">${h(t(key))}</h4><div class="packs-looks">${ls.map(lookCard).join('')}</div>` : ''; };
    const musics = ['auto', ...P.music, 'none']; if (!musics.includes(d.music)) d.music = 'auto';
    const libHtml = P.library.length ? KINDS.map(k => { const cs = P.library.filter(c => c.kind === k); return cs.length ? `<div class="packs-kind"><small>${h(kindName(k))}</small><div class="libpick">${cs.map(it =>
        `<button type="button" class="pick" aria-pressed="${d.library.has(it.id)}" data-pcard="${h(it.id)}" title="${h(it.notes || '')}">${it.images?.[0] ? `<img src="/files/${h(it.images[0])}" alt="">` : `<span class="noimg">${h((it.title || '?').slice(0, 1))}</span>`}<span>${h(it.title || kindName(it.kind))}</span></button>`).join('')}</div></div>` : ''; }).join('') + `<small class="hint">${h(t('packs.f.lib.max'))}</small>`
      : `<p class="hint">${h(t('packs.f.lib.empty'))} <button type="button" class="link" id="packsGoLib">${h(t('packs.f.lib.go'))}</button></p>`;
    ed.classList.toggle('packs-closed', !P.open);
    ed.innerHTML = `<div class="packs-edhead"><h2 id="packsEdH">${h(d.id ? t('packs.ed.edit') : d.captured ? t('packs.ed.capture') : t('packs.ed.new'))}</h2>
        <button type="button" class="btn packs-toggle" id="packsToggle" aria-expanded="${P.open}" aria-controls="packsForm">${h(t('packs.ed.toggle'))}</button></div>
      <form id="packsForm" autocomplete="off" novalidate>
        <label class="field"><span>${h(t('packs.f.title'))}</span><input type="text" name="title" maxlength="120" required value="${h(d.title)}" placeholder="${h(t('packs.f.title.ph'))}"></label>
        <label class="field"><span>${h(t('packs.f.desc'))}</span><textarea name="description" rows="2" maxlength="400" placeholder="${h(t('packs.f.desc.ph'))}">${h(d.description)}</textarea></label>
        <div class="field"><span id="packsLookL">${h(t('packs.f.look'))}</span><div class="packs-lookbox" role="radiogroup" aria-labelledby="packsLookL">${group('tvhead', 'looks.tvhead') + group('motion', 'looks.motion')}</div>
          <small class="hint" id="packsLookHint"></small></div>
        <div class="field"><span id="packsFmtL">${h(t('packs.f.format'))}</span><div class="seg small" role="radiogroup" aria-labelledby="packsFmtL">
          <button type="button" role="radio" data-pf="16:9" aria-checked="false">▭ 16:9</button><button type="button" role="radio" data-pf="9:16" aria-checked="false">▯ 9:16</button></div></div>
        <label class="field"><span>${h(t('packs.f.duration'))} <b id="packsDur"></b></span><input type="range" name="duration" min="15" max="300" step="5" value="${h(d.duration)}"></label>
        <div class="field"><span id="packsLangL">${h(t('packs.f.lang'))}</span><div class="seg small" role="radiogroup" aria-labelledby="packsLangL">
          <button type="button" role="radio" data-pl="ru" aria-checked="false">RU</button><button type="button" role="radio" data-pl="en" aria-checked="false">EN</button><button type="button" role="radio" data-pl="both" aria-checked="false">${h(t('packs.f.both'))}</button></div></div>
        <div class="field"><span>${h(t('packs.f.voices'))}</span><div class="packs-voices">${['ru', 'en'].map(l => `<div class="packs-vrow" data-pvrow="${l}"><b>${l.toUpperCase()}</b>
          <input type="text" data-pv="${l}" maxlength="80" value="${h(d.voices[l] || '')}" placeholder="${h(t('packs.f.voice.ph'))}" aria-label="${h(t('packs.f.voice.aria', { l: l.toUpperCase() }))}"></div>`).join('')}</div></div>
        <label class="field"><span>${h(t('packs.f.music'))}</span><select name="music" class="sel">${musics.map(m => `<option value="${h(m)}"${m === d.music ? ' selected' : ''}>${h(musicName(m))}</option>`).join('')}</select></label>
        <label class="field"><span>${h(t('packs.f.arc'))}</span><select name="arc" class="sel">${['auto', 'heartbeat', 'payoff'].map(a => `<option value="${a}"${a === d.arc ? ' selected' : ''}>${h(tr('arc.' + a, a))}</option>`).join('')}</select></label>
        <label class="check"><input type="checkbox" name="captions"${d.captions ? ' checked' : ''}> <span>${h(t('packs.f.captions'))}</span></label>
        <div class="field packs-libfield"><span>${h(t('packs.f.lib'))}</span>${libHtml}</div>
        <label class="field"><span>${h(t('packs.f.cast'))}</span><textarea name="castIdeas" rows="2" maxlength="3000" placeholder="${h(t('packs.f.cast.ph'))}">${h(d.castIdeas)}</textarea></label>
        <label class="field"><span>${h(t('packs.f.world'))}</span><textarea name="worldIdeas" rows="2" maxlength="3000" placeholder="${h(t('packs.f.world.ph'))}">${h(d.worldIdeas)}</textarea></label>
        <label class="field"><span>${h(t('packs.f.notes'))}</span><textarea name="notes" rows="6" maxlength="4000" placeholder="${h(t('packs.f.notes.ph'))}">${h(d.notes)}</textarea><small class="hint">${h(t('packs.f.notes.hint'))}</small></label>
        <div class="field" id="packsRefsField"><span>${h(t('packs.f.refs'))}</span><div class="packs-refs" id="packsRefs"></div></div>
        <div class="packs-edbtns"><button type="submit" class="btn primary" id="packsSave">${h(d.id ? t('packs.save') : t('packs.save.new'))}</button>
          <button type="button" class="btn" id="packsCancel">${h(d.id || d.captured ? t('packs.cancel') : t('packs.reset'))}</button></div>
        <p class="formmsg${P.edBad ? ' err' : ''}" id="packsEdMsg" role="status">${h(P.edMsg)}</p>
      </form>`;
    const f = ed.querySelector('#packsForm');
    ed.querySelector('#packsToggle').addEventListener('click', () => { collect(); P.open = !P.open; ed.classList.toggle('packs-closed', !P.open); ed.querySelector('#packsToggle').setAttribute('aria-expanded', String(P.open)); });
    ed.querySelectorAll('[data-plook]').forEach(b => b.addEventListener('click', () => { if (d.look !== b.dataset.plook) d.theme = null; d.look = b.dataset.plook; fit(d); sync(); }));
    ed.querySelectorAll('[data-pf]').forEach(b => b.addEventListener('click', () => { d.format = b.dataset.pf; fit(d); sync(); }));
    ed.querySelectorAll('[data-pl]').forEach(b => b.addEventListener('click', () => { d.lang = b.dataset.pl; fit(d); sync(); }));
    ed.querySelectorAll('[data-pcard]').forEach(b => b.addEventListener('click', () => {
      const id = b.dataset.pcard;
      if (d.library.has(id)) d.library.delete(id); else if (d.library.size < 12) d.library.add(id);
      b.setAttribute('aria-pressed', String(d.library.has(id)));
    }));
    ed.querySelector('#packsGoLib')?.addEventListener('click', () => setView('library'));
    f.elements.duration.addEventListener('input', () => { d.duration = +f.elements.duration.value; sync(); });
    ed.querySelector('#packsCancel').addEventListener('click', () => { P.draft = blank(); P.open = false; sayEd(''); drawEditor(); });
    f.addEventListener('submit', save);
    drawRefs(); sync();
  }
  function drawRefs() {
    const box = view.querySelector('#packsRefs'), d = P.draft; if (!box) return;
    view.querySelector('#packsRefsField').hidden = !d.references.length;
    box.innerHTML = d.references.map((r, i) => { const name = r.title || r.author || t('packs.f.refs.untitled'); return `<span class="chip packs-ref"><span>${h(name)}</span><button type="button" data-prm="${i}" aria-label="${h(t('packs.f.refs.rm', { t: name }))}">×</button></span>`; }).join('');
    box.querySelectorAll('[data-prm]').forEach(b => b.addEventListener('click', () => { d.references.splice(+b.dataset.prm, 1); drawRefs(); (box.querySelector('[data-prm]') || view.querySelector('#packsSave'))?.focus(); }));
  }
  // draft → pressed states, without rebuilding the form
  function sync() {
    const ed = view.querySelector('#packsEditor'), d = P.draft, m = motion(d.look);
    if (P.looks.length && !lookInfo(d.look)) d.look = 'doodle';
    ed.querySelectorAll('[data-plook]').forEach(b => b.setAttribute('aria-checked', String(b.dataset.plook === d.look)));
    ed.querySelectorAll('[data-pf]').forEach(b => { b.setAttribute('aria-checked', String(b.dataset.pf === d.format)); b.disabled = m && b.dataset.pf === '16:9'; });
    ed.querySelectorAll('[data-pl]').forEach(b => { b.setAttribute('aria-checked', String(b.dataset.pl === d.lang)); b.disabled = m && b.dataset.pl === 'both'; });
    ed.querySelectorAll('[data-pvrow]').forEach(r => { r.hidden = !(d.lang === 'both' || d.lang === r.dataset.pvrow); });
    ed.querySelector('#packsLookHint').textContent = m ? t('packs.f.look.motion') : '';
    ed.querySelector('#packsDur').textContent = `${d.duration} ${t('sec')}`;
  }
  async function save(e) {
    e.preventDefault(); collect();
    const d = P.draft, btn = view.querySelector('#packsSave');
    if (P.busy) return;
    if (!d.title.trim()) { sayEd(t('packs.need.title'), true); view.querySelector('#packsForm').elements.title.focus(); return; }
    P.busy = true; btn.disabled = true; btn.textContent = t('packs.saving'); sayEd('');
    try {
      const p = await api(d.id ? `/api/packs/${d.id}` : '/api/packs', { method: 'POST', body: payload(d) });
      P.draft = blank(); P.open = false; P.busy = false; sayEd(''); drawEditor(); say(t('packs.saved', { t: p.title }));
      await loadPacks();
      view.querySelector(`.packs-card[data-id="${CSS.escape(p.id)}"] [data-act=use]`)?.focus();
    } catch (err) { P.busy = false; btn.disabled = false; btn.textContent = d.id ? t('packs.save') : t('packs.save.new'); sayEd(t('packs.err', { e: err.message }), true); }
  }

  // ─── Studio tab: "Save as pack" on a storyboarded or finished job ───────────
  let FJ = null;   // { jobId, open, title, busy, msg, bad, saved } survives the detail card being re-rendered
  TVH.on('detail:render', ({ job, el } = {}) => {
    if (!el) return;
    el.querySelectorAll('.packs-fromjob').forEach(x => x.remove());
    if (!job || !['done', 'storyboard'].includes(job.status)) return;
    if (FJ?.jobId !== job.id) FJ = { jobId: job.id, open: false, title: String(job.brief?.topic || job.id).slice(0, 80), busy: false, msg: '', bad: false, saved: false };
    const box = document.createElement('div'); box.className = 'packs-fromjob'; el.append(box); drawFromJob(box);
  });
  function drawFromJob(box, focus) {
    const s = FJ;
    box.innerHTML = s.open ? `<form class="packs-fjform"><label for="packsFjTitle">${h(t('packs.fj.label'))}</label>
        <div class="packs-fjrow"><input type="text" id="packsFjTitle" maxlength="120" value="${h(s.title)}"${s.busy ? ' disabled' : ''}>
          <button type="submit" class="btn primary"${s.busy ? ' disabled' : ''}>${h(s.busy ? t('packs.fj.saving') : t('packs.fj.save'))}</button>
          <button type="button" class="btn" data-fj="cancel"${s.busy ? ' disabled' : ''}>${h(t('packs.fj.cancel'))}</button></div>
        <small class="hint">${h(t('packs.fj.hint'))}</small><p class="formmsg${s.bad ? ' err' : ''}" role="status">${h(s.msg)}</p></form>`
      : `<button type="button" class="btn" data-fj="open">${h(t('packs.fj.btn'))}</button>
        <span class="formmsg${s.bad ? ' err' : ''}" role="status">${h(s.msg)}</span>${s.saved ? ` <button type="button" class="link" data-fj="go">${h(t('packs.fj.open'))}</button>` : ''}`;
    const inp = box.querySelector('#packsFjTitle');
    inp?.addEventListener('input', () => { s.title = inp.value; });
    box.querySelector('[data-fj=open]')?.addEventListener('click', () => { s.open = true; s.msg = ''; s.bad = false; drawFromJob(box, true); });
    box.querySelector('[data-fj=cancel]')?.addEventListener('click', () => { s.open = false; s.msg = ''; drawFromJob(box, true); });
    box.querySelector('[data-fj=go]')?.addEventListener('click', () => setView('packs'));
    box.querySelector('form')?.addEventListener('submit', async e => {
      e.preventDefault(); if (s.busy) return;
      if (!s.title.trim()) { s.msg = t('packs.need.title'); s.bad = true; return drawFromJob(box, true); }
      s.busy = true; s.msg = ''; drawFromJob(box);
      try { const p = await api('/api/packs/from-job', { method: 'POST', body: { jobId: s.jobId, title: s.title.trim() } }); Object.assign(s, { busy: false, open: false, saved: true, bad: false, msg: t('packs.fj.saved', { t: p.title }) }); loadPacks(); }
      catch (err) { Object.assign(s, { busy: false, bad: true, msg: t('packs.err', { e: err.message }) }); }
      const live = document.querySelector('.packs-fromjob') || box; if (FJ === s) drawFromJob(live, true);
    });
    if (focus) (inp || box.querySelector('[data-fj=open]'))?.focus();
    if (focus && inp) inp.select();
  }

  // ─── wiring ─────────────────────────────────────────────────────
  TVH.view('packs', { show() { if (!view.firstChild) build(); loadAll(); } });
  TVH.on('ui:lang', () => {
    if (view.firstChild) { collect(); P.msg = ''; P.edMsg = ''; build(); }
    const box = document.querySelector('.packs-fromjob'); if (box && FJ) drawFromJob(box);
  });
  api('/api/packs').then(list => { if (P.packs == null) { P.packs = list; setCount(); drawGrid(); } }).catch(() => {});
})();
