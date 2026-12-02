// Shared style gallery for the quick brief and the planner.
const lookNameFor = look => I18N.en['look.' + look.id] ? t('look.' + look.id) : look.label;
const lookDescription = look => I18N.en['look.' + look.id + '.d'] ? t('look.' + look.id + '.d') : '';
const lookImage = look => look.id === 'auto' ? '<span class="look-auto-mark" aria-hidden="true">✦</span>' :
  '<img src="/ui/look-' + h(look.id) + '.jpg" alt="" loading="lazy" decoding="async">';

function lookPicker(looks, selected, title) {
  const look = looks.find(item => item.id === selected);
  const label = look ? lookNameFor(look) : selected;
  return `<button type="button" class="look-trigger" data-catalog aria-haspopup="dialog" aria-label="${h(title)} · ${h(label)}">
    ${look ? lookImage(look) : ''}<span><b>${h(label)}</b><small>${h(look && lookDescription(look) || t('catalog.open'))}</small></span><i aria-hidden="true">↗</i>
  </button>`;
}

function openLookCatalog({ looks, selected, trigger, onChoose }) {
  const dialog = document.createElement('dialog');
  dialog.className = 'look-dialog';
  dialog.setAttribute('aria-labelledby', 'catalogTitle');
  dialog.innerHTML = `<div class="catalog-head">
    <div><h2 id="catalogTitle">${h(t('catalog.h'))}</h2><p>${h(t('catalog.help'))}</p></div>
    <form method="dialog"><button class="btn" aria-label="${h(t('vdlg.close'))}">×</button></form>
  </div>
  <div class="catalog-controls"><input type="search" aria-label="${h(t('catalog.search'))}" placeholder="${h(t('catalog.search'))}">
  <div class="catalog-filters" aria-label="${h(t('catalog.category'))}">${['all', 'template', 'graphic', 'story', 'game', 'motion'].map(category =>
    `<button type="button" data-category="${category}" aria-pressed="${category === 'all'}">${h(t('catalog.' + category))}</button>`).join('')}</div></div>
  <div class="catalog-results"></div>`;
  const search = dialog.querySelector('input'), results = dialog.querySelector('.catalog-results');
  let category = 'all';
  const display = () => {
    const query = search.value.trim().toLocaleLowerCase();
    const matches = looks.filter(look => (category === 'all' || look.category === category) &&
      [look.id, lookNameFor(look), lookDescription(look), look.label].join(' ').toLocaleLowerCase().includes(query));
    results.innerHTML = matches.length ? `<div class="catalog-grid">${matches.map(look => `<button type="button" class="catalog-card"
      data-look-choice="${h(look.id)}" aria-pressed="${look.id === selected}">
      <span class="catalog-frame">${lookImage(look)}${look.formats?.length ? `<small>${h(look.formats.join(' / '))}</small>` : ''}</span>
      <span class="catalog-copy"><b>${h(lookNameFor(look))}</b><small>${h(lookDescription(look))}</small>
      ${look.available === false ? `<small class="catalog-unavailable">${h(t('catalog.unavailable'))}</small>` : ''}</span>
    </button>`).join('')}</div>` : `<p class="hint" role="status">${h(t('catalog.empty'))}</p>`;
  };
  search.addEventListener('input', display);
  dialog.addEventListener('click', event => {
    const filter = event.target.closest('[data-category]');
    if (filter) {
      category = filter.dataset.category;
      dialog.querySelectorAll('[data-category]').forEach(button => button.setAttribute('aria-pressed', String(button === filter)));
      display();
    }
    const card = event.target.closest('[data-look-choice]');
    if (card) { dialog.close(); onChoose(card.dataset.lookChoice); }
    else if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener('close', () => {
    dialog.remove();
    (trigger.isConnected ? trigger : document.querySelector('main:not([hidden]) [data-catalog]'))?.focus({ preventScroll: true });
  }, { once: true });
  document.body.append(dialog);
  display();
  dialog.showModal();
  search.focus();
}

const defaultEngine = status => status?.codex?.cli && status.codex.login !== false ? 'codex' :
  status?.claude?.cli && status.claude.cliLogin !== false ? 'cli' : 'session';
function codexModelField(codex, selected, id) {
  if (!codex?.models?.length) return '';
  const fallback = codex.models.find(model => model.id === codex.defaultModel)?.label || codex.defaultModel;
  return `<label class="model-field"><span>${h(t('codex.model'))}</span>
    <select id="${id}">
      <option value="">${h(t('codex.default', { model: fallback }))}</option>
      ${codex.models.map(model => `<option value="${h(model.id)}"${selected === model.id ? ' selected' : ''}>${h(model.label)} · ${h(t('codex.' + (model.id.endsWith('astra') ? 'astra' : 'sol')))}</option>`).join('')}
    </select>
    ${codex.login === false ? `<small class="hint">${h(t('codex.login'))}</small>` : ''}
  </label>`;
}
