// Handoff: a compact row on the job card to export the brief for Claude Code or Codex, or to run Codex CLI on it.
// Plugs into the detail card through the `detail:render` event; the result dialog lives in document.body.
Object.assign(I18N.ru, {
  'handoff.label': 'Кому отдать:', 'handoff.claude': 'Экспорт для Claude', 'handoff.codex': 'Экспорт для Codex', 'handoff.run': 'Запустить в Codex CLI',
  'handoff.busy': 'Собираю пакет…', 'handoff.starting': 'Запускаю Codex…', 'handoff.aria': 'Передать бриф исполнителю',
  'handoff.h.claude': 'Пакет для Claude Code', 'handoff.h.codex': 'Пакет для Codex', 'handoff.folder': 'Папка пакета', 'handoff.files': 'Файлы', 'handoff.prompt': 'Промпт',
  'handoff.copy': 'Скопировать промпт', 'handoff.copied': 'Скопировано', 'handoff.copyFail': 'Не скопировалось: выдели текст и нажми Ctrl+C',
  'handoff.open': 'Открыть папку', 'handoff.openCodex': 'Открыть в Codex Desktop', 'handoff.close': 'Закрыть',
  'handoff.opened.codex-app': 'Попросил Codex Desktop открыть папку студии.', 'handoff.opened.folder': 'Папка открыта в проводнике.', 'handoff.opened.none': 'Открыть не получилось: скопируй путь и открой вручную.',
  'handoff.next.codex': 'Что дальше: открой в Codex Desktop папку студии {studio} как проект и вставь промпт. Codex напишет историю и сдаст раскадровку сюда, в приложение; рендер запускаешь ты.',
  'handoff.next.claude': 'Что дальше: запусти claude в папке студии {studio} и вставь промпт. Раскадровка появится здесь, рендер запускаешь ты.',
  'handoff.nodocs': 'Справочники движка не нашлись на этом компьютере, пакет без них неполный. Установи плагин tvhead и экспортируй ещё раз.',
  'handoff.err': 'Не получилось:', 'handoff.hint.run': 'Codex CLI {v} напишет историю по плану и сдаст раскадровку. Рендер начнётся только после твоего «Рендерить».',
});
Object.assign(I18N.en, {
  'handoff.label': 'Hand off:', 'handoff.claude': 'Export for Claude', 'handoff.codex': 'Export for Codex', 'handoff.run': 'Run in Codex CLI',
  'handoff.busy': 'Building the package…', 'handoff.starting': 'Starting Codex…', 'handoff.aria': 'Hand the brief to an executor',
  'handoff.h.claude': 'Package for Claude Code', 'handoff.h.codex': 'Package for Codex', 'handoff.folder': 'Package folder', 'handoff.files': 'Files', 'handoff.prompt': 'Prompt',
  'handoff.copy': 'Copy prompt', 'handoff.copied': 'Copied', 'handoff.copyFail': 'Could not copy: select the text and press Ctrl+C',
  'handoff.open': 'Open folder', 'handoff.openCodex': 'Open in Codex Desktop', 'handoff.close': 'Close',
  'handoff.opened.codex-app': 'Asked Codex Desktop to open the studio folder.', 'handoff.opened.folder': 'The folder is open in the file manager.', 'handoff.opened.none': 'Could not open it: copy the path and open it by hand.',
  'handoff.next.codex': 'Next: open the studio folder {studio} as a project in Codex Desktop and paste the prompt. Codex writes the story and hands the storyboard back to this app; you start the render.',
  'handoff.next.claude': 'Next: run claude in the studio folder {studio} and paste the prompt. The storyboard shows up here; you start the render.',
  'handoff.nodocs': 'The engine reference docs were not found on this computer, so the package is incomplete. Install the tvhead plugin and export again.',
  'handoff.err': 'That did not work:', 'handoff.hint.run': 'Codex CLI {v} writes the story from the plan and hands in the storyboard. The render starts only after you press Render.',
});

(() => {
  const SHOW = ['brief', 'revise', 'error', 'storyboard'], RUN = ['brief', 'revise', 'error'];
  let status = null, last = null, pkg = null;   // /api/handoff/status, the last { job, el }, the package shown in the dialog

  function dialog() {
    let d = document.getElementById('handoffDlg');
    if (d) return d;
    d = document.createElement('dialog'); d.id = 'handoffDlg'; d.setAttribute('aria-labelledby', 'handoffTitle');
    document.body.appendChild(d);
    d.addEventListener('click', async e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.act === 'close') d.close();
      if (b.dataset.act === 'copy') copy(d.querySelector('textarea'), d.querySelector('[data-role=msg]'));
      if (b.dataset.act === 'open') {
        const msg = d.querySelector('[data-role=msg]'); b.disabled = true;
        try { const r = await api('/api/handoff/export', { method: 'POST', body: { jobId: pkg.jobId, target: pkg.target, open: b.dataset.how } }); msg.textContent = t('handoff.opened.' + (r.opened?.opened || 'none')); }
        catch (err) { msg.textContent = `${t('handoff.err')} ${err.message}`; }
        b.disabled = false;
      }
    });
    return d;
  }
  async function copy(ta, msg) {
    let ok = false;
    try { await navigator.clipboard.writeText(ta.value); ok = true; }
    catch { ta.focus(); ta.select(); try { ok = document.execCommand('copy'); } catch {} }
    msg.textContent = t(ok ? 'handoff.copied' : 'handoff.copyFail');
  }
  function showPackage() {
    if (!pkg) return;
    const d = dialog(), codex = pkg.target === 'codex';
    d.innerHTML = `<div class="dlg">
      <h3 id="handoffTitle">${h(t('handoff.h.' + pkg.target))}</h3>
      ${pkg.docs ? '' : `<div class="notice">${h(t('handoff.nodocs'))}</div>`}
      <p class="hint" style="max-width:70ch">${h(t('handoff.next.' + pkg.target, { studio: pkg.studio }))}</p>
      <label class="hint" for="handoffDir">${h(t('handoff.folder'))}</label>
      <input id="handoffDir" readonly value="${h(pkg.dir)}" style="width:100%">
      <p class="hint">${h(t('handoff.files'))}: ${pkg.files.map(f => `<code>${h(f)}</code>`).join(' · ')}</p>
      <label class="hint" for="handoffPrompt">${h(t('handoff.prompt'))}</label>
      <textarea id="handoffPrompt" readonly rows="9" style="width:100%;font:13px/1.4 ui-monospace,monospace">${h(pkg.prompt)}</textarea>
      <p class="hint" data-role="msg" role="status" aria-live="polite"></p>
      <div class="row end" style="flex-wrap:wrap">
        <button type="button" class="btn" data-act="open" data-how="folder">${h(t('handoff.open'))}</button>
        ${codex && status?.codex.cli ? `<button type="button" class="btn" data-act="open" data-how="codex">${h(t('handoff.openCodex'))}</button>` : ''}
        <button type="button" class="btn primary" data-act="copy">${h(t('handoff.copy'))}</button>
        <button type="button" class="btn" data-act="close">${h(t('handoff.close'))}</button>
      </div></div>`;
    if (!d.open) d.showModal();
  }

  function row({ job, el }) {
    last = { job, el };
    el.querySelector('.handoff-row')?.remove();
    if (!job || !SHOW.includes(job.status)) return;
    const r = document.createElement('div');
    r.className = 'handoff-row'; r.setAttribute('role', 'group'); r.setAttribute('aria-label', t('handoff.aria'));
    const canRun = status?.codex.cli && RUN.includes(job.status) && !job.running;
    r.innerHTML = `<div class="row" style="flex-wrap:wrap"><span class="meta">${h(t('handoff.label'))}</span>
      <button type="button" class="btn" data-target="claude">${h(t('handoff.claude'))}</button>
      <button type="button" class="btn" data-target="codex">${h(t('handoff.codex'))}</button>
      ${canRun ? codexModelField(status.codex, job.brief?.codexModel || LS.get('codexModel', ''), 'handoffCodexModel') : ''}
      ${canRun ? `<button type="button" class="btn" data-run="codex" title="${h(t('handoff.hint.run', { v: status.codex.version || '' }))}">${h(t('handoff.run'))}</button>` : ''}</div>
      <p class="err" data-role="err" role="alert" hidden></p>`;
    const fail = e => { const p = r.querySelector('[data-role=err]'); p.textContent = `${t('handoff.err')} ${e.message}`; p.hidden = false; };
    const busy = (b, key) => { const old = b.textContent; r.querySelectorAll('button').forEach(x => x.disabled = true); b.textContent = t(key); return () => { r.querySelectorAll('button').forEach(x => x.disabled = false); b.textContent = old; }; };
    r.addEventListener('click', async e => {
      const b = e.target.closest('button'); if (!b || b.disabled) return;
      if (b.dataset.target) {
        const done = busy(b, 'handoff.busy');
        try { pkg = { ...(await api('/api/handoff/export', { method: 'POST', body: { jobId: job.id, target: b.dataset.target } })), jobId: job.id, target: b.dataset.target }; showPackage(); }
        catch (err) { fail(err); }
        done();
      } else if (b.dataset.run) {
        const done = busy(b, 'handoff.starting');
        try { const j = await api('/api/handoff/run', { method: 'POST', body: { jobId: job.id, target: 'codex', codexModel: r.querySelector('#handoffCodexModel')?.value || '' } }); TVH.emit('jobs:changed', j); await refreshJobs(); await refreshDetail(true); }
        catch (err) { fail(err); done(); }
      }
    });
    el.appendChild(r);
  }

  TVH.on('detail:render', row);
  TVH.on('ui:lang', () => { if (last?.el?.isConnected) row(last); if (document.getElementById('handoffDlg')?.open) showPackage(); });
  api('/api/handoff/status').then(s => { status = s; if (last?.el?.isConnected) row(last); }).catch(() => {});
})();
