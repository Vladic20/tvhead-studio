// Clipper tab (3.0): drives Stream Clipper (a separate local app) through /api/clipper/*: the studio starts it as a sidecar and proxies its API.
// Left: sidecar status and the new-run form. Right: runs, live job progress (SSE), clips of a run with decisions, text edits and re-render.
// Payloads mirror the clipper's own page (sclip/ui/index.html). Everything that comes from the clipper is escaped with h().
Object.assign(I18N.ru, {
  'clipper.h': 'Клипер', 'clipper.lead': 'Ссылка на запись стрима → лучшие моменты → вертикальные клипы с субтитрами, хуком и подписью.',
  'clipper.st.missing': 'не найден', 'clipper.st.stopped': 'остановлен', 'clipper.st.starting': 'запускается', 'clipper.st.running': 'работает', 'clipper.st.error': 'ошибка',
  'clipper.missing.p': 'Папка Stream Clipper не нашлась. Это отдельная программа: в её папке лежат app.py и sclip/ui/server.py. Укажи полный путь к ней.',
  'clipper.missing.dir': 'Папка Stream Clipper', 'clipper.missing.ph': 'C:\\Users\\…\\Cliper', 'clipper.missing.save': 'Сохранить', 'clipper.missing.saving': 'Проверяю папку…',
  'clipper.stopped.p': 'Клипер не запущен. Студия поднимет его в фоне, без окна.', 'clipper.start': 'Запустить клипер', 'clipper.stop': 'Остановить', 'clipper.retry': 'Попробовать ещё раз',
  'clipper.starting.p': 'Запускаю Stream Clipper. Обычно это 5–15 секунд.',
  'clipper.err.p': 'Клипер не запустился.', 'clipper.err.python': 'Не нашёлся Python. Поставь Python 3.11 или новее и добавь его в PATH, потом нажми «Попробовать ещё раз».',
  'clipper.err.requirements': 'Не хватает библиотек Python. Выполни в терминале эту команду и попробуй ещё раз:', 'clipper.err.log': 'Причина в журнале ниже. Если не хватает библиотек, поможет эта команда:',
  'clipper.err.logsum': 'Последние строки журнала', 'clipper.err.nolog': 'Журнал пуст.',
  'clipper.running.own': 'запущен студией', 'clipper.running.ext': 'был запущен отдельно, студия его не остановит', 'clipper.open': 'Открыть полное приложение клипера', 'clipper.open.hint': 'Ключи, модели и тонкие настройки живут там.',
  'clipper.new.h': 'Новая нарезка', 'clipper.url': 'Ссылка или путь к файлу', 'clipper.url.ph': 'https://www.twitch.tv/videos/…', 'clipper.url.hint': 'Twitch, YouTube или видеофайл на этом компьютере.',
  'clipper.profile': 'Профиль', 'clipper.profile.auto': 'Авто (по названию и игре)', 'clipper.profile.stream': 'Сольный стрим', 'clipper.profile.esports': 'Трансляция с комментаторами',
  'clipper.top': 'Сколько клипов', 'clipper.more': 'Ещё настройки', 'clipper.layout': 'Раскладка кадра', 'clipper.layout.auto': 'по стримеру',
  'clipper.scan': 'Без чата: искать окнами по всему ролику', 'clipper.probe': 'Прочитать данные ссылки для сметы (нужна сеть)',
  'clipper.estimate': 'Смета', 'clipper.estimating': 'Считаю смету…', 'clipper.find': 'Найти моменты', 'clipper.finding': 'Ставлю в очередь…', 'clipper.need.url': 'Вставь ссылку на запись или путь к файлу.',
  'clipper.est.h': 'Смета', 'clipper.est.profile': 'профиль {p}', 'clipper.est.time': 'Время', 'clipper.est.total': 'всего около {n} мин', 'clipper.est.nometa': 'Данные ссылки ещё не читались, цифры грубые. Отметь «Прочитать данные ссылки» в настройках и пересчитай.',
  'clipper.est.cant': 'Квоты не хватает: смотри отмеченные строки сметы.', 'clipper.est.local': 'Расшифровать локально и запустить', 'clipper.est.llm': 'Запросы к модели', 'clipper.est.stt': 'Аудио на расшифровку', 'clipper.est.cands': 'Кандидаты → финалисты', 'clipper.sec': 'сек',
  'clipper.t.download': 'загрузка', 'clipper.t.loudness': 'громкость', 'clipper.t.chat': 'чат', 'clipper.t.transcribe': 'расшифровка', 'clipper.t.judge': 'судья', 'clipper.t.render': 'рендер',
  'clipper.keys.missing': 'Не заданы ключи: {list}. Клипер работает и без них, но {what}.', 'clipper.keys.or': 'моменты выберет скоринг, без судьи и подписей', 'clipper.keys.groq': 'субтитров не будет без локального whisper', 'clipper.keys.where': 'Вписать ключи',
  'clipper.runs.h': 'Прогоны', 'clipper.runs.empty': 'Прогонов пока нет. Вставь ссылку слева и нажми «Найти моменты».', 'clipper.runs.clips': 'клипов: {n}', 'clipper.runs.acc': 'одобрено {a} из {n}', 'clipper.runs.noacc': 'без решений', 'clipper.refresh': 'Обновить',
  'clipper.job.h': 'Идёт работа', 'clipper.job.run': 'Нарезка', 'clipper.job.render': 'Рендер выбранных', 'clipper.job.rerender': 'Перерендер клипа', 'clipper.job.layout': 'Перерендер с новой раскладкой',
  'clipper.job.eta': 'осталось около {t}', 'clipper.job.log': 'Журнал', 'clipper.job.lost': 'Связь с клипером прервалась, подключаюсь снова…', 'clipper.job.close': 'Скрыть',
  'clipper.stage.queued': 'очередь', 'clipper.stage.source': 'источник', 'clipper.stage.audio': 'аудио', 'clipper.stage.chat': 'чат', 'clipper.stage.scoring': 'скоринг', 'clipper.stage.transcribe': 'расшифровка',
  'clipper.stage.judge_a': 'отсев', 'clipper.stage.judge_b': 'упаковка', 'clipper.stage.render': 'рендер', 'clipper.stage.done': 'готово', 'clipper.stage.error': 'ошибка',
  'clipper.run.pick': 'Выбери прогон выше, чтобы посмотреть клипы.', 'clipper.run.loading': 'Загружаю прогон…', 'clipper.run.cands': 'кандидатов {n}', 'clipper.run.clips': 'клипов {n}', 'clipper.run.source': 'источник',
  'clipper.run.acc': 'Одобрено {a} из {n}', 'clipper.run.accall': 'все прогоны: {p}% ({a} из {n})', 'clipper.run.wait': 'ждут решения: {n}', 'clipper.run.noclips': 'В этом прогоне нет отрендеренных клипов. Открой кандидатов ниже, отметь нужные и нажми «Отрендерить выбранные».',
  'clipper.run.nostrong': 'Сильных моментов нет: судья не поставил высокую оценку ни одному кандидату, рендер не запускался. Если момент хороший, отметь его среди кандидатов и отрендерь.',
  'clipper.run.signal': 'График сигнала', 'clipper.run.signal.alt': 'График: чат, реакции, звук и пики по минутам',
  'clipper.clip.none': 'Клип не отрендерен', 'clipper.clip.sec': '{n} сек', 'clipper.clip.score': 'Оценка судьи и скоринг', 'clipper.clip.nojudge': 'без судьи', 'clipper.clip.mb': '{n} МБ',
  'clipper.clip.hook': 'Хук на экране', 'clipper.clip.hook.own': 'Своё значение…', 'clipper.clip.hook.ph': 'Свой хук, до 5 слов', 'clipper.clip.hook.hint': 'Хук и границы вшиты в видео: они меняются кнопкой «Перерендерить».',
  'clipper.clip.title': 'Заголовок', 'clipper.clip.desc': 'Описание', 'clipper.clip.start': 'Начало, сек', 'clipper.clip.end': 'Конец, сек',
  'clipper.clip.approve': 'Одобрить', 'clipper.clip.reject': 'Отклонить', 'clipper.clip.copy': 'Копировать подпись', 'clipper.clip.copy.for': 'Скопировать подпись для {p}', 'clipper.clip.rerender': 'Перерендерить', 'clipper.clip.download': 'Скачать',
  'clipper.clip.saved': 'Текст сохранён', 'clipper.clip.copied': 'Скопировано: {n} знаков', 'clipper.clip.nocopy': 'Браузер не дал доступ к буферу обмена', 'clipper.clip.rendering': 'Рендер идёт…',
  'clipper.clip.approved': 'Одобрен', 'clipper.clip.rejected': 'Отклонён', 'clipper.clip.saving': 'Сохраняю…',
  'clipper.cat.funny': 'смешно', 'clipper.cat.fail': 'фейл', 'clipper.cat.clutch': 'клатч', 'clipper.cat.rage': 'рейдж', 'clipper.cat.shock': 'шок', 'clipper.cat.wholesome': 'душевно', 'clipper.cat.bug': 'баг', 'clipper.cat.hype': 'хайп', 'clipper.cat.other': 'другое', 'clipper.cat.break': 'перерыв',
  'clipper.cands.h': 'Все кандидаты ({n})', 'clipper.cands.render': 'Отрендерить выбранные', 'clipper.cands.hint': 'Отмеченные кандидаты получат подпись от модели и рендер. Это занимает минуты и тратит бесплатную квоту.',
  'clipper.cands.none': 'Отметь хотя бы одного кандидата.', 'clipper.cands.queued': 'Рендер поставлен в очередь.', 'clipper.cands.in': 'уже в клипах', 'clipper.cands.pick': 'Выбрать кандидата на {t}', 'clipper.cands.listen': 'Послушать 20 секунд вокруг {t}', 'clipper.cands.noaudio': 'Аудио этого прогона нет в кеше.',
  'clipper.down': 'Клипер не отвечает. Проверь его состояние слева.',
});
Object.assign(I18N.en, {
  'clipper.h': 'Clipper', 'clipper.lead': 'A stream VOD link → the best moments → vertical clips with subtitles, a hook and a caption.',
  'clipper.st.missing': 'not found', 'clipper.st.stopped': 'stopped', 'clipper.st.starting': 'starting', 'clipper.st.running': 'running', 'clipper.st.error': 'error',
  'clipper.missing.p': 'The Stream Clipper folder was not found. It is a separate program: its folder holds app.py and sclip/ui/server.py. Enter the full path to it.',
  'clipper.missing.dir': 'Stream Clipper folder', 'clipper.missing.ph': 'C:\\Users\\…\\Cliper', 'clipper.missing.save': 'Save', 'clipper.missing.saving': 'Checking the folder…',
  'clipper.stopped.p': 'The clipper is not running. The studio starts it in the background, without a window.', 'clipper.start': 'Start clipper', 'clipper.stop': 'Stop', 'clipper.retry': 'Try again',
  'clipper.starting.p': 'Starting Stream Clipper. This usually takes 5–15 seconds.',
  'clipper.err.p': 'The clipper did not start.', 'clipper.err.python': 'Python was not found. Install Python 3.11 or newer, add it to PATH, then press "Try again".',
  'clipper.err.requirements': 'Python libraries are missing. Run this command in a terminal and try again:', 'clipper.err.log': 'The reason is in the log below. If libraries are missing, this command helps:',
  'clipper.err.logsum': 'Last log lines', 'clipper.err.nolog': 'The log is empty.',
  'clipper.running.own': 'started by the studio', 'clipper.running.ext': 'was started separately, the studio will not stop it', 'clipper.open': 'Open the full Clipper app', 'clipper.open.hint': 'Keys, models and fine settings live there.',
  'clipper.new.h': 'New run', 'clipper.url': 'Link or file path', 'clipper.url.ph': 'https://www.twitch.tv/videos/…', 'clipper.url.hint': 'Twitch, YouTube or a video file on this computer.',
  'clipper.profile': 'Profile', 'clipper.profile.auto': 'Auto (by title and game)', 'clipper.profile.stream': 'Solo stream', 'clipper.profile.esports': 'Broadcast with casters',
  'clipper.top': 'How many clips', 'clipper.more': 'More settings', 'clipper.layout': 'Frame layout', 'clipper.layout.auto': 'by streamer',
  'clipper.scan': 'No chat: scan the whole video in windows', 'clipper.probe': 'Read the link metadata for the estimate (needs network)',
  'clipper.estimate': 'Estimate', 'clipper.estimating': 'Estimating…', 'clipper.find': 'Find moments', 'clipper.finding': 'Queueing…', 'clipper.need.url': 'Paste a VOD link or a file path.',
  'clipper.est.h': 'Estimate', 'clipper.est.profile': 'profile {p}', 'clipper.est.time': 'Time', 'clipper.est.total': 'about {n} min in total', 'clipper.est.nometa': 'The link metadata has not been read yet, so the numbers are rough. Tick "Read the link metadata" in the settings and estimate again.',
  'clipper.est.cant': 'Not enough quota: see the marked rows of the estimate.', 'clipper.est.local': 'Transcribe locally and run', 'clipper.est.llm': 'Model requests', 'clipper.est.stt': 'Audio to transcribe', 'clipper.est.cands': 'Candidates → finalists', 'clipper.sec': 's',
  'clipper.t.download': 'download', 'clipper.t.loudness': 'loudness', 'clipper.t.chat': 'chat', 'clipper.t.transcribe': 'transcript', 'clipper.t.judge': 'judge', 'clipper.t.render': 'render',
  'clipper.keys.missing': 'Keys not set: {list}. The clipper works without them, but {what}.', 'clipper.keys.or': 'moments are picked by scoring, with no judge and no captions', 'clipper.keys.groq': 'there are no subtitles without local whisper', 'clipper.keys.where': 'Enter the keys',
  'clipper.runs.h': 'Runs', 'clipper.runs.empty': 'No runs yet. Paste a link on the left and press "Find moments".', 'clipper.runs.clips': 'clips: {n}', 'clipper.runs.acc': '{a} of {n} approved', 'clipper.runs.noacc': 'no decisions', 'clipper.refresh': 'Refresh',
  'clipper.job.h': 'Working', 'clipper.job.run': 'Clipping', 'clipper.job.render': 'Rendering the selected', 'clipper.job.rerender': 'Re-rendering a clip', 'clipper.job.layout': 'Re-rendering with a new layout',
  'clipper.job.eta': 'about {t} left', 'clipper.job.log': 'Log', 'clipper.job.lost': 'The connection to the clipper dropped, reconnecting…', 'clipper.job.close': 'Hide',
  'clipper.stage.queued': 'queue', 'clipper.stage.source': 'source', 'clipper.stage.audio': 'audio', 'clipper.stage.chat': 'chat', 'clipper.stage.scoring': 'scoring', 'clipper.stage.transcribe': 'transcript',
  'clipper.stage.judge_a': 'shortlist', 'clipper.stage.judge_b': 'packaging', 'clipper.stage.render': 'render', 'clipper.stage.done': 'done', 'clipper.stage.error': 'error',
  'clipper.run.pick': 'Pick a run above to see its clips.', 'clipper.run.loading': 'Loading the run…', 'clipper.run.cands': '{n} candidates', 'clipper.run.clips': '{n} clips', 'clipper.run.source': 'source',
  'clipper.run.acc': '{a} of {n} approved', 'clipper.run.accall': 'all runs: {p}% ({a} of {n})', 'clipper.run.wait': 'waiting for a decision: {n}', 'clipper.run.noclips': 'This run has no rendered clips. Open the candidates below, tick the ones you want and press "Render selected".',
  'clipper.run.nostrong': 'No strong moments: the judge gave no candidate a high score, so nothing was rendered. If a moment is good, tick it among the candidates and render it.',
  'clipper.run.signal': 'Signal chart', 'clipper.run.signal.alt': 'Chart: chat, reactions, sound and peaks by minute',
  'clipper.clip.none': 'The clip is not rendered', 'clipper.clip.sec': '{n} s', 'clipper.clip.score': 'Judge score and scoring', 'clipper.clip.nojudge': 'no judge', 'clipper.clip.mb': '{n} MB',
  'clipper.clip.hook': 'On-screen hook', 'clipper.clip.hook.own': 'Your own…', 'clipper.clip.hook.ph': 'Your hook, up to 5 words', 'clipper.clip.hook.hint': 'The hook and the bounds are burnt into the video: "Re-render" applies them.',
  'clipper.clip.title': 'Title', 'clipper.clip.desc': 'Description', 'clipper.clip.start': 'Start, s', 'clipper.clip.end': 'End, s',
  'clipper.clip.approve': 'Approve', 'clipper.clip.reject': 'Reject', 'clipper.clip.copy': 'Copy caption', 'clipper.clip.copy.for': 'Copy the caption for {p}', 'clipper.clip.rerender': 'Re-render', 'clipper.clip.download': 'Download',
  'clipper.clip.saved': 'Text saved', 'clipper.clip.copied': 'Copied: {n} characters', 'clipper.clip.nocopy': 'The browser refused clipboard access', 'clipper.clip.rendering': 'Rendering…',
  'clipper.clip.approved': 'Approved', 'clipper.clip.rejected': 'Rejected', 'clipper.clip.saving': 'Saving…',
  'clipper.cat.funny': 'funny', 'clipper.cat.fail': 'fail', 'clipper.cat.clutch': 'clutch', 'clipper.cat.rage': 'rage', 'clipper.cat.shock': 'shock', 'clipper.cat.wholesome': 'wholesome', 'clipper.cat.bug': 'bug', 'clipper.cat.hype': 'hype', 'clipper.cat.other': 'other', 'clipper.cat.break': 'break',
  'clipper.cands.h': 'All candidates ({n})', 'clipper.cands.render': 'Render selected', 'clipper.cands.hint': 'The ticked candidates get a caption from the model and a render. It takes minutes and uses the free quota.',
  'clipper.cands.none': 'Tick at least one candidate.', 'clipper.cands.queued': 'The render is queued.', 'clipper.cands.in': 'already a clip', 'clipper.cands.pick': 'Select the candidate at {t}', 'clipper.cands.listen': 'Listen to 20 seconds around {t}', 'clipper.cands.noaudio': 'The audio of this run is not in the cache.',
  'clipper.down': 'The clipper does not answer. Check its state on the left.',
});

(() => {
  const root = $('#clipperView'), X = '/api/clipper/x';
  if (!root) return;
  const STAGES = ['source', 'audio', 'chat', 'scoring', 'transcribe', 'judge_a', 'judge_b', 'render', 'done'];
  const S = { st: null, cs: null, run: LS.get('clipper.run', null), data: null, job: null, es: null, est: null, tried: false, timer: 0, built: false, busy: '',
    form: { url: '', profile: '', top: null, layout: '', scan: false, probe: false, ...LS.get('clipper.form', {}) } };
  const q = s => root.querySelector(s);
  const hms = s => { s = Math.max(0, Math.round(s || 0)); return `${Math.floor(s / 3600)}:${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`; };
  const enc = encodeURIComponent, tk = (key, fallback) => I18N.en[key] ? t(key) : fallback;
  const put = (el, html) => { if (el && el._html !== html) { el._html = html; el.innerHTML = html; return true; } return false; };   // skip identical repaints: keeps focus, inputs and players
  const media = m => { const [p, v] = String(m || '').split('?'); return X + p.split('/').map(s => enc(s)).join('/') + (v ? '?' + v.replace(/[^\w=&.-]/g, '') : ''); };
  // the clipper answers errors as { detail }, the studio proxy as { error, code }
  async function capi(path, body) {
    const r = await fetch(X + path, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => null);
    if (!r.ok) throw new Error(j?.code === 'clipper_down' || j?.code === 'clipper_stopped' ? t('clipper.down') : typeof j?.detail === 'string' ? j.detail : j?.error || `HTTP ${r.status}`);
    return j;
  }
  const say = (el, text, bad) => { if (el) { el.textContent = text || ''; el.classList.toggle('err', !!bad); } };

  // ─── skeleton (rebuilt on language change; the regions are repainted separately) ───
  function build() {
    S.built = true;
    root.innerHTML = `<div class="clipper-grid">
      <section class="card clipper-side" aria-labelledby="clpH">
        <div class="clipper-head"><h2 id="clpH">${t('clipper.h')}</h2><span id="clpChip" aria-live="polite"></span></div>
        <p class="hint clipper-lead">${t('clipper.lead')}</p>
        <div id="clpStatus"></div>
        <form id="clpForm" autocomplete="off" hidden>
          <h3>${t('clipper.new.h')}</h3>
          <label class="field"><span>${t('clipper.url')}</span><input type="text" name="url" placeholder="${h(t('clipper.url.ph'))}" spellcheck="false"><small class="hint">${t('clipper.url.hint')}</small></label>
          <div class="clipper-two">
            <label class="field"><span>${t('clipper.profile')}</span><select name="profile" class="sel">${['', 'stream', 'esports'].map(p => `<option value="${p}">${t('clipper.profile.' + (p || 'auto'))}</option>`).join('')}</select></label>
            <label class="field"><span>${t('clipper.top')}</span><input type="number" name="top" min="1" max="40" inputmode="numeric"></label>
          </div>
          <details class="more"><summary>${t('clipper.more')}</summary>
            <label class="field"><span>${t('clipper.layout')}</span><select name="layout" class="sel"></select></label>
            <label class="check"><input type="checkbox" name="scan"> <span>${t('clipper.scan')}</span></label>
            <label class="check"><input type="checkbox" name="probe"> <span>${t('clipper.probe')}</span></label>
          </details>
          <div class="clipper-actions"><button type="button" class="btn" id="clpEstBtn">${t('clipper.estimate')}</button><button type="submit" class="btn primary" id="clpRunBtn">${t('clipper.find')}</button></div>
          <p class="formmsg" id="clpFormMsg" role="status"></p>
          <div id="clpEst"></div>
          <div id="clpKeys"></div>
        </form>
      </section>
      <div class="clipper-work">
        <section id="clpJob" class="card clipper-job" aria-live="polite" hidden></section>
        <section aria-labelledby="clpRunsH"><div class="clipper-head"><h3 id="clpRunsH">${t('clipper.runs.h')}</h3></div><div id="clpRuns"></div></section>
        <section id="clpRun" class="card clipper-run" hidden></section>
      </div></div>`;
    const f = q('#clpForm');
    f.url.value = S.form.url; f.profile.value = S.form.profile; f.scan.checked = !!S.form.scan; f.probe.checked = !!S.form.probe; if (S.form.top) f.top.value = S.form.top;
    f.addEventListener('input', readForm);
    f.addEventListener('submit', e => { e.preventDefault(); startRun({}); });
    q('#clpEstBtn').onclick = estimate;
    root.onclick = onClick; root.onchange = onChange;
    S.layoutsFor = null; paint(); paintJob(); paintRun();
  }
  function readForm() {
    const f = q('#clpForm');
    S.form = { url: f.url.value.trim(), profile: f.profile.value, top: +f.top.value || null, layout: f.layout.value, scan: f.scan.checked, probe: f.probe.checked };
    LS.set('clipper.form', S.form);
  }
  // the same body the clipper's own form sends (paid and telegram stay off here: they live in the full app)
  const formBody = () => ({ url: S.form.url, top: S.form.top, layout: S.form.layout, scan: S.form.scan, paid: '', profile: S.form.profile, telegram: false, probe: S.form.probe });

  // ─── status, form availability, keys, runs ───
  function paint() {
    if (!S.built) return;
    const st = S.st || { state: 'starting' }, s = st.state, run = s === 'running';
    put(q('#clpChip'), `<span class="chip ${{ running: 'done', error: 'error', starting: 'rendering', stopped: 'brief', missing: 'brief' }[s] || ''}">${t('clipper.st.' + s)}${run && st.version ? ` · v${h(st.version)}` : ''}</span>`);
    let html = '';
    if (s === 'missing') html = `<div class="notice"><p>${t('clipper.missing.p')}</p><label class="field"><span>${t('clipper.missing.dir')}</span><input type="text" id="clpDir" placeholder="${h(t('clipper.missing.ph'))}" spellcheck="false"></label>
      <button type="button" class="btn primary" data-act="savedir">${t('clipper.missing.save')}</button><p class="formmsg" id="clpDirMsg" role="status"></p></div>`;
    else if (s === 'stopped') html = `<p>${t('clipper.stopped.p')}</p><button type="button" class="btn primary big" data-act="start">${t('clipper.start')}</button>`;
    else if (s === 'starting') html = `<div class="wait" role="status">${tvSvg()}<span>${t('clipper.starting.p')}</span></div>`;
    else if (s === 'error') {
      const code = st.hint?.code || 'log';
      html = `<div class="notice" role="alert"><p><b>${t('clipper.err.p')}</b> <span class="meta">${h(st.error || '')}</span></p><p>${t('clipper.err.' + (I18N.en['clipper.err.' + code] ? code : 'log'))}</p>
        ${st.hint?.command && code !== 'python' ? `<p><code class="clipper-cmd">${h(st.hint.command)}</code></p>` : ''}
        <details><summary>${t('clipper.err.logsum')}</summary><pre class="clipper-log">${h(st.log || t('clipper.err.nolog'))}</pre></details>
        <button type="button" class="btn primary" data-act="start">${t('clipper.retry')}</button></div>`;
    } else html = `<p class="clipper-open"><a href="${h(st.url)}" target="_blank" rel="noopener">${t('clipper.open')}</a><small class="hint">${t('clipper.open.hint')} ${t(st.owned ? 'clipper.running.own' : 'clipper.running.ext')}${st.owned ? ` · <button type="button" class="link" data-act="stop">${t('clipper.stop')}</button>` : ''}</small></p>`;
    put(q('#clpStatus'), html);
    q('#clpForm').hidden = !run;
    const cs = run ? S.cs : null;
    if (cs && S.layoutsFor !== cs) {   // real options from the clipper's /api/state
      const f = q('#clpForm'), opts = `<option value="">${t('clipper.layout.auto')}</option>` + (cs.layouts || []).map(l => `<option>${h(l)}</option>`).join('');
      if (put(f.layout, opts)) f.layout.value = (cs.layouts || []).includes(S.form.layout) ? S.form.layout : '';
      if (!f.top.value && cs.defaults?.top) f.top.value = cs.defaults.top;
      S.layoutsFor = cs; readForm();
    }
    const miss = cs ? [['OPENROUTER_API_KEY', 'OpenRouter', 'clipper.keys.or'], ['GROQ_API_KEY', 'Groq', 'clipper.keys.groq']].filter(k => !cs.keys?.[k[0]]?.set) : [];
    put(q('#clpKeys'), miss.length ? `<p class="hint clipper-keys">${h(t('clipper.keys.missing', { list: miss.map(k => k[1]).join(', '), what: miss.map(k => t(k[2])).join('; ') }))} <a href="${h(st.url)}#keys" target="_blank" rel="noopener">${t('clipper.keys.where')}</a></p>` : '');
    const runs = cs?.runs || [];
    put(q('#clpRuns'), !run ? '' : !runs.length ? `<p class="empty hint">${t('clipper.runs.empty')}</p>` : `<div class="jobs" role="list">${runs.map(r => `<button type="button" class="job" role="listitem" data-run="${h(r.run)}" aria-current="${r.run === S.run}">
      <span class="t">${h(r.title || r.run)}</span><span class="meta">${hms(r.duration)} · ${t('clipper.runs.clips', { n: +r.clips || 0 })} · ${r.acceptance?.total ? t('clipper.runs.acc', { a: +r.acceptance.approved, n: +r.acceptance.total }) : t('clipper.runs.noacc')}</span></button>`).join('')}</div>`);
    if (!run) { q('#clpRun').hidden = true; q('#clpJob').hidden = true; }
    else { q('#clpRun').hidden = false; q('#clpJob').hidden = !S.job; }
    count();
  }
  function count() {
    const n = S.st?.state === 'running' && S.data ? S.data.clips.filter(c => !c.decision).length : 0, el = $('#clipperCount');
    if (el) el.textContent = n || '';
    const w = q('#clpWait'); if (w) w.textContent = n ? t('clipper.run.wait', { n }) : '';
  }

  // ─── polling: every 4 s while the tab is open and the window visible ───
  async function tick() {
    clearTimeout(S.timer);
    if (root.hidden || document.hidden) return;
    try {
      S.st = await api('/api/clipper/status');
      if (S.st.state === 'stopped' && !S.tried) { S.tried = true; S.st = await api('/api/clipper/start', { method: 'POST' }); }   // first open in this session
      if (S.st.state === 'running') {
        S.cs = await capi('/api/state');
        const live = S.cs.current_job && (S.cs.jobs || []).find(j => j.id === S.cs.current_job);
        if (live && (!S.job || S.job.final)) follow(live.id, { kind: live.kind, target: live.target });   // a job that runs already (page reload, or started in the full app)
        if (!S.data && !S.loading && !S.runErr) { const runs = S.cs.runs || [], pick = runs.find(r => r.run === S.run) || runs[0]; if (pick) openRun(pick.run); else { S.run = null; paintRun(); } }
      } else if (S.es) { S.es.close(); S.es = null; }
    } catch (e) { if (!S.st) S.st = { state: 'error', error: e.message, hint: { code: 'log' } }; }
    paint();
    S.timer = setTimeout(tick, S.st?.state === 'starting' ? 1500 : 4000);
  }
  async function act(name, btn) {
    if (name === 'start') { S.tried = true; S.st = { ...S.st, state: 'starting' }; paint(); try { await api('/api/clipper/start', { method: 'POST' }); } catch {} return tick(); }
    if (name === 'stop') { try { await api('/api/clipper/stop', { method: 'POST' }); } catch {} S.cs = null; return tick(); }
    if (name === 'savedir') {
      const msg = q('#clpDirMsg'); btn.disabled = true; say(msg, t('clipper.missing.saving'));
      try { await api('/api/clipper/config', { method: 'POST', body: { dir: q('#clpDir').value.trim() } }); S.tried = false; tick(); }
      catch (e) { say(msg, e.message, true); btn.disabled = false; }
    }
  }

  // ─── estimate and start ───
  async function estimate() {
    readForm(); const msg = q('#clpFormMsg'), btn = q('#clpEstBtn');
    if (!S.form.url) { say(msg, t('clipper.need.url'), true); return q('#clpForm').url.focus(); }
    btn.disabled = true; say(msg, t('clipper.estimating'));
    try { S.est = await capi('/api/estimate', formBody()); say(msg, ''); } catch (e) { S.est = null; say(msg, e.message, true); }
    btn.disabled = false; paintEst();
  }
  function paintEst() {
    const e = S.est, box = q('#clpEst');
    if (!e) return put(box, '');
    const times = Object.entries(e.time_sec || {}).map(([k, v]) => `${h(tk('clipper.t.' + k, k))} ${fmt(v)}`).join(' · '), pn = e.panel;
    const rows = pn ? (pn.rows || []).map(r => `<div class="${r.ok ? '' : 'bad'}"><dt>${h(r.label)}</dt><dd>${h(r.value)}${r.hint ? `<small class="hint">${h(r.hint)}</small>` : ''}</dd></div>`).join('')
      : `<div><dt>${t('clipper.est.llm')}</dt><dd>${+e.llm_requests || 0}</dd></div><div><dt>${t('clipper.est.stt')}</dt><dd>${+e.stt_audio_seconds || 0} ${t('clipper.sec')} · ${h(e.stt_provider || '')}</dd></div><div><dt>${t('clipper.est.cands')}</dt><dd>${+e.candidates || 0} → ${+e.finalists || 0}</dd></div>`;
    const local = pn && !pn.can_run && (pn.rows || []).some(r => r.key === 'groq' && r.local_ok);
    put(box, `<div class="clipper-est"><h3>${t('clipper.est.h')}</h3><p class="meta">${h(e.title || '')}${e.duration ? ` · ${hms(e.duration)}` : ''}${e.profile ? ` · ${h(t('clipper.est.profile', { p: tk('clipper.profile.' + e.profile, e.profile) }))}` : ''}</p>
      <dl>${rows}<div><dt>${t('clipper.est.time')}</dt><dd>${times}<small class="hint">${t('clipper.est.total', { n: Math.ceil((+e.time_total_sec || 0) / 60) })}</small></dd></div></dl>
      ${e.meta_cached === false ? `<p class="hint">${t('clipper.est.nometa')}</p>` : ''}${(e.warnings || []).map(w => `<p class="notice">${h(w)}</p>`).join('')}
      ${pn && !pn.can_run ? `<p class="err">${t('clipper.est.cant')}</p>` : ''}${local ? `<button type="button" class="btn" data-act="local">${t('clipper.est.local')}</button>` : ''}</div>`);
    q('#clpRunBtn').disabled = !!(pn && !pn.can_run);
  }
  async function startRun(extra) {
    readForm(); const msg = q('#clpFormMsg'), btn = q('#clpRunBtn');
    if (!S.form.url) { say(msg, t('clipper.need.url'), true); return q('#clpForm').url.focus(); }
    btn.disabled = true; say(msg, t('clipper.finding'));
    try { const r = await capi('/api/jobs', { ...formBody(), ...extra }); say(msg, ''); follow(r.job_id, { kind: 'run', target: S.form.url }); q('#clpJob').scrollIntoView({ block: 'nearest' }); }
    catch (e) { say(msg, e.message, true); }
    btn.disabled = false;
  }

  // ─── live job: SSE through the proxy; every (re)connect replays the events from the start, so the state is rebuilt ───
  function follow(id, { kind = 'run', target = '', onDone } = {}) {
    if (S.es) S.es.close();
    const job = S.job = { id, kind, target, stage: 'queued', pct: 0, msg: '', eta: 0, log: [], lost: false, final: null };
    const open = () => {
      const es = S.es = new EventSource(`${X}/api/jobs/${enc(id)}/events`);
      es.onopen = () => { job.log = []; job.lost = false; };
      es.onmessage = m => {
        if (S.job !== job) return es.close();
        let ev; try { ev = JSON.parse(m.data); } catch { return; }
        if (ev.log) { job.log.push(String(ev.msg || '')); if (job.log.length > 300) job.log.splice(0, 100); }
        else { if (ev.stage) job.stage = ev.stage; if (ev.pct != null) job.pct = Math.max(0, Math.min(100, +ev.pct || 0)); if (ev.msg) job.msg = ev.msg; job.eta = +ev.eta_sec || 0; }
        if (ev.final) {
          es.close(); S.es = null; job.final = ev;
          if (onDone) onDone(ev); else if (ev.stage === 'done' && ev.run) openRun(ev.run);
          tick();
        }
        paintJob();
      };
      es.onerror = async () => {
        if (S.job !== job || job.final) return;
        job.lost = true; paintJob();
        if (es.readyState !== 2) return;   // the browser reconnects by itself; a closed stream (502, 404) is retried here while the job lives
        try { const l = await capi('/api/jobs'); if (!(l.jobs || []).some(j => j.id === id && (j.status === 'queued' || j.status === 'running'))) { S.job = null; S.es = null; if (onDone) onDone({ stage: 'error', msg: '' }); return paintJob(); } } catch {}
        setTimeout(() => { if (S.job === job && !job.final && !root.hidden) open(); else if (S.job === job && !job.final) { S.job = null; paintJob(); } }, 3000);
      };
    };
    open(); paintJob();
  }
  function paintJob() {
    const box = q('#clpJob'), j = S.job;
    if (!box) return;
    box.hidden = !j || S.st?.state !== 'running';
    if (!j) return put(box, '');
    const full = j.kind === 'run', err = j.stage === 'error', done = j.stage === 'done';
    const steps = (full ? STAGES : ['render', 'done']).map((s, i, a) => { const k = a.indexOf(j.stage); return `<li class="step ${done || (k >= 0 && i < k) ? 'done' : s === j.stage ? 'now' : ''}"${s === j.stage ? ' aria-current="step"' : ''}>${t('clipper.stage.' + s)}</li>`; }).join('');
    const head = `<div class="clipper-head"><h3>${tk('clipper.job.' + j.kind, t('clipper.job.h'))}</h3><span class="chip ${err ? 'error' : done ? 'done' : 'rendering'}">${tk('clipper.stage.' + j.stage, h(j.stage))} · ${Math.round(j.pct)}%</span>
      ${j.final ? `<button type="button" class="link" data-act="closejob">${t('clipper.job.close')}</button>` : ''}</div><p class="meta clipper-target">${h(j.target || '')}</p>`;
    const bar = box.querySelector('.bar i');
    if (box._key === j.id + UI && bar) {   // same job: touch only what moves, the log stays open
      box.querySelector('.clipper-jobhead').innerHTML = head; box.querySelector('.steps').innerHTML = steps; bar.style.width = j.pct + '%';
      box.querySelector('.bar').setAttribute('aria-valuenow', Math.round(j.pct));
    } else {
      box._key = j.id + UI; box._html = null;
      box.innerHTML = `<div class="clipper-jobhead">${head}</div><ol class="steps">${steps}</ol><div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(j.pct)}" aria-label="${h(t('clipper.job.h'))}"><i style="width:${j.pct}%"></i></div>
        <p class="clipper-msg"></p><details><summary>${t('clipper.job.log')}</summary><pre class="clipper-log"></pre></details>`;
    }
    const msg = box.querySelector('.clipper-msg');
    msg.textContent = j.lost && !j.final ? t('clipper.job.lost') : [j.msg, !j.final && j.eta > 0 ? t('clipper.job.eta', { t: fmt(j.eta) }) : ''].filter(Boolean).join(' · ');
    msg.classList.toggle('err', err);
    const pre = box.querySelector('.clipper-log'), stick = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 30;
    pre.textContent = j.log.join('\n'); if (stick) pre.scrollTop = pre.scrollHeight;
  }

  // ─── run detail ───
  async function openRun(run) {
    S.run = run; LS.set('clipper.run', run); S.loading = true;
    if (S.data?.run !== run) { S.data = null; paintRun(); }
    try { S.data = await capi(`/api/runs/${enc(run)}`); S.runErr = null; } catch (e) { S.data = null; S.runErr = e.message; }
    S.loading = false; paintRun(); paint();
  }
  const clipOf = el => S.data?.clips.find(c => String(c.clip_id) === el.closest('[data-clip]')?.dataset.clip);
  function clipCard(c) {
    const n = String(c.clip_id).padStart(2, '0'), variants = [...new Set([c.hook, ...(c.hook_variants || [])].filter(Boolean))], id = `clp${c.clip_id}`;
    const badge = `${c.llm_score ? `${+c.llm_score}/10` : h(c.judge_note || t('clipper.clip.nojudge'))} · ${h(c.score ?? '')}`;
    return `<article class="clipper-clip ${c.decision === 'approve' || c.decision === 'reject' ? c.decision : ''}" data-clip="${h(c.clip_id)}" aria-label="#${n} ${h(c.title || '')}">
      <div class="clipper-frame">${c.media ? `<video src="${h(media(c.media))}" controls preload="metadata" playsinline aria-label="#${n} ${h(c.title || '')}"></video>` : `<span class="hint">${t('clipper.clip.none')}</span>`}<span class="num">#${n}</span></div>
      <div class="clipper-body">
        <div class="clipper-chips"><span class="chip" title="${h(t('clipper.clip.score'))}">${badge}</span>${c.category ? `<span class="chip">${h(tk('clipper.cat.' + c.category, c.category))}</span>` : ''}${c.size_mb ? `<span class="meta">${t('clipper.clip.mb', { n: +c.size_mb })}</span>` : ''}</div>
        <p class="meta">${hms(c.start)}–${hms(c.end)} · ${t('clipper.clip.sec', { n: Math.round(c.end - c.start) })}</p>
        ${c.reason ? `<p class="clipper-reason">${h(c.reason)}</p>` : ''}
        <label class="field"><span>${t('clipper.clip.title')}</span><input type="text" data-f="title" maxlength="80" value="${h(c.title || '')}"></label>
        <label class="field"><span>${t('clipper.clip.desc')}</span><textarea data-f="desc" rows="3">${h(c.description || '')}</textarea></label>
        ${(c.tags || []).length || c.credit ? `<p class="meta clipper-tags">${h((c.tags || []).join(' '))}${c.credit ? `<br>${h(c.credit)}` : ''}</p>` : ''}
        <label class="field"><span>${t('clipper.clip.hook')}</span><select data-f="hook" class="sel">${variants.map(v => `<option${v === c.hook ? ' selected' : ''}>${h(v)}</option>`).join('')}<option value="__own">${t('clipper.clip.hook.own')}</option></select>
          <input type="text" data-f="own" maxlength="60" placeholder="${h(t('clipper.clip.hook.ph'))}" aria-label="${h(t('clipper.clip.hook.ph'))}" hidden></label>
        <div class="clipper-two"><label class="field"><span>${t('clipper.clip.start')}</span><input type="number" step="0.1" data-f="start" value="${+c.start || 0}"></label>
          <label class="field"><span>${t('clipper.clip.end')}</span><input type="number" step="0.1" data-f="end" value="${+c.end || 0}"></label></div>
        <small class="hint">${t('clipper.clip.hook.hint')}</small>
        <div class="clipper-actions"><button type="button" class="btn" data-act="approve" aria-pressed="${c.decision === 'approve'}">${t('clipper.clip.approve')}</button><button type="button" class="btn" data-act="reject" aria-pressed="${c.decision === 'reject'}">${t('clipper.clip.reject')}</button></div>
        <div class="clipper-actions small"><button type="button" class="btn" data-act="copy">${t('clipper.clip.copy')}</button>${['shorts', 'reels', 'tiktok'].filter(p => c.platform?.[p]).map(p => `<button type="button" class="btn" data-act="copyp" data-p="${p}" aria-label="${h(t('clipper.clip.copy.for', { p: { shorts: 'Shorts', reels: 'Reels', tiktok: 'TikTok' }[p] }))}">${{ shorts: 'Shorts', reels: 'Reels', tiktok: 'TikTok' }[p]}</button>`).join('')}
          <button type="button" class="btn" data-act="rerender">${t('clipper.clip.rerender')}</button>${c.media ? `<a class="btn" href="${h(media(c.media))}" download="${h(c.file || `clip-${n}.mp4`)}">${t('clipper.clip.download')}</a>` : ''}</div>
        <p class="formmsg" role="status" id="${id}Msg"></p>
      </div></article>`;
  }
  function paintRun() {
    const box = q('#clpRun'), d = S.data;
    if (!box) return;
    if (!d) { put(box, `<p class="empty hint">${S.runErr ? `<span class="err">${h(S.runErr)}</span>` : S.loading ? t('clipper.run.loading') : t('clipper.run.pick')}</p>`); return count(); }
    const m = d.meta || {}, a = d.acceptance || {}, all = d.acceptance_all || {}, cands = d.all_candidates || [], src = /^https?:\/\//i.test(m.url || '') ? m.url : '';
    const src2 = { peak: 'peak', viewer_clip: 'viewer clip', 'peak+viewer_clip': 'peak + clip', heatmap: 'heatmap', scan: 'scan' };
    put(box, `<div class="dhead"><div><h2>${h(m.title || d.run)}</h2><p class="meta">${[m.uploader ? h(m.uploader) : '', hms(m.duration), t('clipper.run.cands', { n: +d.candidates || 0 }), t('clipper.run.clips', { n: d.clips.length }), src ? `<a href="${h(src)}" target="_blank" rel="noopener">${t('clipper.run.source')}</a>` : ''].filter(Boolean).join(' · ')}</p></div>
        <div class="clipper-acc"><span id="clpAcc" aria-live="polite"></span><b id="clpWait"></b><button type="button" class="link" data-act="reload">${t('clipper.refresh')}</button></div></div>
      ${(d.notices || []).filter(n => !/NVIDIA/.test(n)).map(n => `<p class="notice">${h(n)}</p>`).join('')}${d.status === 'no_strong_moments' ? `<p class="notice">${t('clipper.run.nostrong')}</p>` : ''}
      ${d.clips.length ? `<div class="clipper-clips">${d.clips.map(clipCard).join('')}</div>` : `<p class="empty hint">${t('clipper.run.noclips')}</p>`}
      <details class="clipper-cands"${d.status === 'no_strong_moments' || !d.clips.length ? ' open' : ''}><summary>${t('clipper.cands.h', { n: cands.length })}</summary>
        <div class="clipper-actions"><button type="button" class="btn primary" data-act="render">${t('clipper.cands.render')}</button><span class="hint">${t('clipper.cands.hint')}</span></div><p class="formmsg" id="clpCandMsg" role="status"></p>
        <ul>${cands.map(c => `<li class="${c.in_clips ? 'in' : ''}">${c.in_clips ? `<span class="chip done">${t('clipper.cands.in')}</span>` : `<input type="checkbox" data-cid="${+c.id}" aria-label="${h(t('clipper.cands.pick', { t: hms(c.peak) }))}">`}
          <b>${hms(c.peak)}</b><button type="button" class="link" data-act="listen" data-cid="${+c.id}" aria-label="${h(t('clipper.cands.listen', { t: hms(c.peak) }))}">▶ 20 ${t('clipper.sec')}</button>
          <span class="meta">${h(c.score ?? '')}${c.llm_score ? ` · ${+c.llm_score}/10` : ''}${c.source ? ` · ${h(src2[c.source] || c.source)}` : ''}${c.category ? ` · ${h(tk('clipper.cat.' + c.category, c.category))}` : ''}</span>
          <span class="why">${h(c.reason || c.judge_note || '')}</span></li>`).join('')}</ul></details>
      ${d.signal ? `<details class="clipper-signal"><summary>${t('clipper.run.signal')}</summary><img loading="lazy" src="${h(media(d.signal))}" alt="${h(t('clipper.run.signal.alt'))}"></details>` : ''}`);
    q('#clpAcc').textContent = accLine(a, all); count();
  }
  const accLine = (a, all) => t('clipper.run.acc', { a: +a.approved || 0, n: +a.total || 0 }) + (all.total ? ` · ${t('clipper.run.accall', { p: Math.round((+all.rate || 0) * 100), a: +all.approved, n: +all.total })}` : '');

  // ─── actions (delegated) ───
  async function onClick(e) {
    const runBtn = e.target.closest('[data-run]'); if (runBtn) return openRun(runBtn.dataset.run);
    const b = e.target.closest('[data-act]'); if (!b) return;
    const a = b.dataset.act, run = S.data?.run, card = b.closest('[data-clip]'), c = card && clipOf(b), msg = card?.querySelector('.formmsg'), f = k => card.querySelector(`[data-f="${k}"]`);
    if (a === 'start' || a === 'stop' || a === 'savedir') return act(a, b);
    if (a === 'local') return startRun({ stt_local: true });
    if (a === 'closejob') { S.job = null; return paintJob(); }
    if (a === 'reload') return run && openRun(run);
    if (a === 'approve' || a === 'reject') {
      b.disabled = true;
      try {
        const r = await capi(`/api/runs/${enc(run)}/clips/${enc(c.clip_id)}/decision`, { decision: a });
        c.decision = a; card.classList.remove('approve', 'reject'); card.classList.add(a);
        card.querySelectorAll('[data-act=approve],[data-act=reject]').forEach(x => x.setAttribute('aria-pressed', x.dataset.act === a));
        say(msg, t(a === 'approve' ? 'clipper.clip.approved' : 'clipper.clip.rejected')); q('#clpAcc').textContent = accLine(r.acceptance || {}, r.acceptance_all || {}); count();
      } catch (err) { say(msg, err.message, true); }
      b.disabled = false; return;
    }
    if (a === 'copy' || a === 'copyp') {   // "copy" takes the fields as they are on screen, like the clipper's "copy all"
      const text = a === 'copyp' ? c.platform?.[b.dataset.p] || '' : [f('title').value, f('desc').value, '', c.credit || '', (c.tags || []).join(' ')].join('\n');
      try { await navigator.clipboard.writeText(text); say(msg, t('clipper.clip.copied', { n: text.length })); } catch { say(msg, t('clipper.clip.nocopy'), true); }
      return;
    }
    if (a === 'rerender') {
      const hook = f('hook').value === '__own' ? f('own').value.trim() : f('hook').value; b.disabled = true; say(msg, t('clipper.clip.rendering'));
      try {
        const r = await capi(`/api/runs/${enc(run)}/clips/${enc(c.clip_id)}/rerender`, { hook, start: +f('start').value, end: +f('end').value });
        follow(r.job_id, { kind: 'rerender', target: `#${String(c.clip_id).padStart(2, '0')} ${c.title || ''}`, onDone: ev => { b.disabled = false; if (ev.stage === 'error') say(msg, ev.msg, true); else if (S.run === run) openRun(run); } });
      } catch (err) { b.disabled = false; say(msg, err.message, true); }
      return;
    }
    if (a === 'render') {
      const ids = [...root.querySelectorAll('.clipper-cands input[data-cid]:checked')].map(x => +x.dataset.cid), cm = q('#clpCandMsg');
      if (!ids.length) return say(cm, t('clipper.cands.none'), true);
      b.disabled = true;
      try { const r = await capi(`/api/runs/${enc(run)}/render`, { ids }); say(cm, t('clipper.cands.queued')); follow(r.job_id, { kind: 'render', target: S.data.meta?.title || run, onDone: () => { if (S.run === run) openRun(run); } }); q('#clpJob').scrollIntoView({ block: 'nearest' }); }
      catch (err) { say(cm, err.message, true); }
      b.disabled = false; return;
    }
    if (a === 'listen') {
      if (S.audio) S.audio.pause();
      S.audio = new Audio(`${X}/api/runs/${enc(run)}/audio/${enc(b.dataset.cid)}`);
      S.audio.play().catch(() => say(q('#clpCandMsg'), t('clipper.cands.noaudio'), true));
    }
  }
  async function onChange(e) {
    const el = e.target, k = el.dataset?.f, card = el.closest('[data-clip]'); if (!k || !card) return;
    const c = clipOf(el), msg = card.querySelector('.formmsg'), f = n => card.querySelector(`[data-f="${n}"]`);
    if (k === 'hook') { f('own').hidden = el.value !== '__own'; if (!f('own').hidden) f('own').focus(); return; }
    if (k !== 'title' && k !== 'desc') return;
    if (f('title').value === c.title && f('desc').value === (c.description || '')) return;
    say(msg, t('clipper.clip.saving'));
    try {   // the clipper cleans the text by its own rules and returns what it stored
      const r = await capi(`/api/runs/${enc(S.data.run)}/clips/${enc(c.clip_id)}/text`, { title: f('title').value, description: f('desc').value });
      c.title = r.title; c.description = r.description; c.copy = r.copy; f('title').value = r.title; f('desc').value = r.description; say(msg, t('clipper.clip.saved'));
    } catch (err) { say(msg, err.message, true); }
  }

  TVH.view('clipper', { show() { if (!S.built) build(); tick(); } });
  TVH.on('ui:lang', () => { if (S.built) { build(); paintEst(); } });
  document.addEventListener('visibilitychange', () => { if (!document.hidden && !root.hidden && S.built) tick(); });
})();
