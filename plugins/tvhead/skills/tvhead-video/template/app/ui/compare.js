// One shared scene selector stays in sync across the three preview frames.
(() => {
  function showComparison(job, trigger) {
    const dialog = document.createElement('dialog');
    dialog.className = 'compare-dialog';
    dialog.setAttribute('aria-labelledby', 'compareTitle');
    const scenes = job.storyboard.scenes;
    dialog.innerHTML = `<header class="compare-header">
      <div><h2 id="compareTitle">${h(t('compare.title'))}</h2><p>${h(t('compare.help'))}</p></div>
      <button type="button" class="btn compare-close" aria-label="${h(t('vdlg.close'))}">×</button>
    </header>
    <div class="compare-controls">
      <label><span>${h(t('compare.scene'))}</span><select>${scenes.map(scene =>
        `<option value="${scene.i}">${h(t('compare.sceneN',{ n: scene.i + 1 }))}${scene.note ? ' · ' + h(scene.note.slice(0, 76)) : ''}</option>`
      ).join('')}</select></label>
      <span class="compare-time hint"></span>
    </div>
    <p class="compare-status" role="status"></p><div class="compare-frames" aria-busy="false"></div>`;

    const status = dialog.querySelector('.compare-status');
    const selector = dialog.querySelector('select');
    const frames = dialog.querySelector('.compare-frames');
    const time = dialog.querySelector('.compare-time');
    let busy = false;

    const showStatus = (message, failed = false) => {
      status.hidden = !message;
      status.classList.toggle('err', failed);
      status.textContent = message;
    };

    async function load() {
      if (busy) return;
      busy = true;
      selector.disabled = true;
      frames.setAttribute('aria-busy', 'true');
      time.textContent = '';
      frames.replaceChildren();
      showStatus(t('compare.loading'));
      try {
        const data = await api('/api/jobs/' + job.id + '/compare', { method: 'POST', body: { scene: Number(selector.value) } });
        if (!dialog.open) return;
        const seconds = new Intl.NumberFormat(UI === 'ru' ? 'ru' : 'en', { maximumFractionDigits: 1 }).format(data.time);
        time.textContent = t('compare.time', { time: seconds + ' ' + t('sec') });
        frames.classList.toggle('portrait-previews', data.format === '9:16');
        frames.innerHTML = data.variants.map(item => `<article class="compare-card">
          <div class="compare-image"><img src="${h(item.url)}" alt="${h(t('look.' + item.look))}" decoding="async"></div>
          <div class="compare-card-label"><h3>${h(t('look.' + item.look))}</h3>
            <p>${h(t(item.presenter === 'builtin' ? 'compare.panda' : 'production.none'))}</p>
            <button type="button" class="btn" aria-label="${h(t('compare.useNamed', { look: t('look.' + item.look) }))}" data-variant="${h(item.id)}">${h(t('compare.use'))}</button>
          </div></article>`).join('');
        frames.querySelectorAll('button').forEach(button => button.addEventListener('click', () => apply(button, data)));
        showStatus('');
      } catch (error) {
        showStatus(error.message, true);
        const retry = document.createElement('button');
        retry.type = 'button'; retry.className = 'btn'; retry.textContent = t('retry');
        retry.addEventListener('click', load);
        frames.append(retry);
      } finally {
        busy = false; selector.disabled = false;
        frames.setAttribute('aria-busy', 'false');
      }
    }

    async function apply(button, { version, scene }) {
      if (busy) return;
      busy = true; selector.disabled = true;
      frames.querySelectorAll('button').forEach(el => { el.disabled = true; });
      showStatus(t('compare.applying'));
      try {
        await api('/api/jobs/' + job.id + '/choosevariant', {
          method: 'POST', body: { variant: button.dataset.variant, version, scene },
        });
        if (dialog.open) dialog.close();
        await refreshJobs();
        await refreshDetail(true);
      } catch (error) {
        showStatus(error.message, true);
        const retry = document.createElement('button');
        retry.type = 'button'; retry.className = 'btn'; retry.textContent = t('compare.refresh');
        retry.addEventListener('click', load);
        frames.replaceChildren(retry);
      } finally {
        busy = false; selector.disabled = false;
      }
    }

    dialog.querySelector('.compare-close').addEventListener('click', () => dialog.close());
    selector.addEventListener('change', load);
    dialog.addEventListener('close', () => {
      dialog.remove();
      (trigger.isConnected ? trigger : document.querySelector('#compareEntry button'))?.focus({ preventScroll: true });
    }, { once: true });
    document.body.append(dialog);
    dialog.showModal();
    load();
  }

  TVH.on('detail:render', ({ job, el }) => {
    const entry = el.querySelector('#compareEntry');
    if (!entry || job.running) return;
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'btn'; button.textContent = t('compare.title');
    const error = document.createElement('p');
    error.className = 'hint err'; error.setAttribute('role','status'); error.hidden = true;
    button.addEventListener('click', () => {
      error.hidden = !state.editing;
      if (state.editing) error.textContent = t('compare.saveFirst');
      else showComparison(job, button);
    });
    entry.append(button, error);
  });
})();
