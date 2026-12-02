// Shared settings for both brief forms. Uploaded files stay in memory until submission.
const productionDrafts = new Map();
let productionCatalog = null;
let productionLoading;
function productionDraft(id) {
  if (!productionDrafts.has(id)) productionDrafts.set(id, LS.get('production:' + id, {
    presenter: { source: 'none', placement: 'bookends', scenes: '', design: {type:'panda',palette:0}, id: '' },
    narration: { mode: 'fish' }, voices: {}, finish: { accent: '', cta: false, text: '' },
  }));
  const draft = productionDrafts.get(id);
  draft.recordings ||= {};
  draft.previewUrls ||= {};
  draft.pending ||= new Set();
  return draft;
}
function productionPayload(id, supported, languages) {
  if (!supported) return undefined;
  const draft = productionDraft(id);
  const { presenter, narration, finish, voices } = draft;
  return { presenter, narration, finish, voices, recordings: Object.fromEntries(languages.filter(l => draft.recordings[l]).map(l => [l, draft.recordings[l]])) };
}
function saveProductionDraft(id) {
  const { presenter, narration, finish, voices } = productionDraft(id);
  LS.set('production:' + id, { presenter, narration, finish, voices });
}
function clearProductionRecordings(id) {
  const d = productionDraft(id);
  Object.values(d.previewUrls).forEach(url => URL.revokeObjectURL(url));
  d.previewUrls = {}; d.recordings = {};
}
function productionField(id, cfg) {
  const d = productionDraft(id), p = d.presenter, catalog = productionCatalog;
  const option = (value, label, active) => `<option value="${h(value)}"${value === active ? ' selected' : ''}>${h(label)}</option>`;
  const field = (path, label, values, active) => `<label><span>${h(t(label))}</span><select data-prod="${path}">${values.map(([value, name]) =>
    option(value, name, active)).join('')}</select></label>`;
  const choices = values => values.map(value => [value, t('production.' + value)]);
  if (!cfg.supported) return `<p class="hint production-limit">${h(t('production.motion'))}</p>`;
  if (!catalog && !productionLoading) {
    productionLoading = api('/api/production').then(data => { productionCatalog = data; redrawProduction(); if (state.view === 'library') loadLibrary(); }).catch(() => null).finally(() => { productionLoading = null; });
  }
  return `<fieldset class="production" data-production="${h(id)}">
  <legend>${h(t('production.title'))}</legend>
  <div class="production-grid">
    ${field('presenter.source','production.presenter', choices(['none','builtin','library']), p.source)}
    ${field('narration.mode','production.audio',choices(['fish','recorded','silent']),d.narration.mode)}
    ${p.source === 'builtin' ? field('presenter.design.type','production.character',choices(catalog?.types || ['panda','raccoon','tv']),p.design.type) : ''}
    ${p.source === 'library' ? field('presenter.id','production.character', [['',t('production.choose')], ...(catalog?.presenters || []).map(x => [x.id,x.title])],p.id) : ''}
    ${p.source !== 'none' ? field('presenter.placement','production.when',choices(['bookends','selected','all']),p.placement) : ''}
    ${p.source !== 'none' && cfg.template ? field('presenter.staging', 'production.staging', choices(['scene','corner']), p.staging || 'scene') : ''}
    ${p.source !== 'none' && p.placement === 'selected' ? `<label><span>${h(t('production.scenes'))}</span><input type="text" data-prod="presenter.scenes" value="${h(p.scenes)}" placeholder="2, 4" inputmode="text"></label>` : ''}
  </div>
  <div class="production-actions">
    <button class="btn" type="button" data-presenter-dialog="upload">${h(t('production.upload'))}</button>
    <button class="btn" type="button" data-presenter-dialog="create">${h(t('production.create'))}</button>
  </div>
  ${d.narration.mode === 'recorded' ? `<div class="production-files">${cfg.languages.map(lang => `<label><span>${h(t('production.recording',{lang:lang.toUpperCase()}))}</span>
    <input type="file" accept=".wav,.mp3,.m4a,.aac,.flac,.ogg,.webm,audio/*" data-recording="${lang}"><small class="hint">${h(d.recordings[lang]?.name || '')}</small>${d.previewUrls[lang] ? `<audio preload="none" controls data-audio-preview="${lang}"></audio><button type="button" class="btn" data-remove-recording="${lang}">${h(t('production.removeAudio'))}</button>` : ''}</label>`).join('')}
    <small class="hint">${h(t('production.timing'))}</small></div>` : ''}
  ${d.narration.mode === 'fish' && !cfg.externalVoices ? `<div class="production-grid production-files">${cfg.languages.map(lang => `<label><span>${h(t('production.voice',{lang:lang.toUpperCase()}))}</span>
    <input type="text" data-prod="voices.${lang}" maxlength="120" value="${h(d.voices[lang] || '')}" placeholder="${h(t('production.default'))}"></label>`).join('')}</div>` : ''}
  ${cfg.template ? `<details class="production-finish" ${d.finish.accent || d.finish.cta ? 'open' : ''}><summary>${h(t('production.finish'))}</summary>
    <div class="production-grid"><label><span>${h(t('production.accent'))}</span><input type="text" data-prod="finish.accent" value="${h(d.finish.accent)}" placeholder="#FF7847" maxlength="7"></label>
    <label class="check"><input type="checkbox" data-prod="finish.cta" ${d.finish.cta ? 'checked' : ''}> ${h(t('production.cta'))}</label>
    ${d.finish.cta ? `<label><span>${h(t('production.ctaText'))}</span><input type="text" maxlength="65" data-prod="finish.text" value="${h(d.finish.text)}"></label>` : ''}</div></details>` : ''}
  <p class="err" role="alert" data-production-error hidden></p>
  </fieldset>`;
}
const productionHosts = new Map();
function attachProduction(id, host, cfg) {
  if (!host) return;
  productionHosts.set(id, {host,cfg});
  host.innerHTML = productionField(id,cfg);
  for (const player of host.querySelectorAll('[data-audio-preview]')) player.src=productionDraft(id).previewUrls[player.dataset.audioPreview];
  if (cfg.externalVoices) document.querySelector('#voices').hidden = cfg.supported && productionDraft(id).narration.mode !== 'fish';
}
function redrawProduction(id, previousPath) {
  for (const [key, {host,cfg}] of productionHosts) {
    if ((!id || key===id) && host.isConnected) {
      attachProduction(key,host,cfg);
      if (previousPath) Array.from(host.querySelectorAll('[data-prod]')).find(el => el.dataset.prod === previousPath)?.focus();
    }
  }
}
function setProductionValue(d, path, value) {
  const keys = path.split('.');
  const target = keys.slice(0,-1).reduce((obj, key) => obj[key],d);
  target[keys.at(-1)] = value;
}
function productionFile(file, max) {
  if (!file || file.size > max * 1048576) return Promise.reject(new Error(t('production.size',{max})));
  return new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({name:file.name,data:reader.result});
    reader.onerror = () => reject(new Error(t('production.fileError')));
    reader.readAsDataURL(file);
  });
}
function productionError(box, text) {
  const output = box.querySelector('[data-production-error]');
  if (output) { output.textContent = text; output.hidden = !text; }
}
document.addEventListener('input', event => {
  const el=event.target, box=el.closest('[data-production]');
  if (box && el.type === 'text' && el.dataset.prod) {
    setProductionValue(productionDraft(box.dataset.production),el.dataset.prod,el.value);
    saveProductionDraft(box.dataset.production);
  }
});
document.addEventListener('change', async event => {
  const el=event.target, box=el.closest('[data-production]');
  if (!box) return;
  const id=box.dataset.production, d=productionDraft(id), path=el.dataset.prod;
  if (path && el.type !== 'text') {
    setProductionValue(d,path,el.type === 'checkbox' ? el.checked : el.value);
    saveProductionDraft(id); redrawProduction(id,path);
  }
  if (el.dataset.recording && el.files[0]) {
    const lang=el.dataset.recording;
    try {
      const file = el.files[0];
      const reading = productionFile(file,30);
      d.pending.add(reading);
      try {
        d.recordings[lang] = await reading;
        if (d.previewUrls[lang]) URL.revokeObjectURL(d.previewUrls[lang]);
        d.previewUrls[lang] = URL.createObjectURL(file);
        redrawProduction(id);
      } finally { d.pending.delete(reading); }
    } catch (error) { productionError(box,error.message); }
  }
});
function presenterPreview(design) {
  const colors = productionCatalog?.palettes[design.palette];
  if (!colors) return '';
  return '<svg viewBox="0 0 360 420" aria-hidden="true">' + presenterArtwork({ ...design, colors }) + '</svg>';
}
async function presenterDialog(id, mode) {
  if (!productionCatalog) {
    productionCatalog = await (productionLoading || api('/api/production'));
    if (!productionCatalog) throw new Error(t('production.fileError'));
  }
  const create = mode === 'create';
  const dialog=document.createElement('dialog');
  dialog.className='presenter-dialog';
  dialog.innerHTML=`<form class="dlg presenter-editor">
    <header><h2>${h(t(create ? 'production.create' : 'production.upload'))}</h2><button class="btn" type="button" data-pres-close aria-label="${h(t('vdlg.close'))}">×</button></header>
    <label><span>${h(t('production.name'))}</span><input type="text" name="title" maxlength="100" required></label>
    ${create ? `<label><span>${h(t('production.direction'))}</span><input type="text" name="direction" maxlength="100" placeholder="${h(t('production.directionHint'))}"></label>
    <button type="button" class="btn" data-pres-roll>${h(t('production.variants'))}</button><div class="presenter-variants"></div>
    <div class="presenter-test"><div><b>${h(t('production.exampleTitle'))}</b><span>${h(t('production.exampleSubtitle'))}</span></div><div class="presenter-test-art"></div></div>` :
    `<label><span>${h(t('production.baseImage'))}</span><input type="file" name="base" required accept="image/png,image/webp"></label>
    <label><span>${h(t('production.talkingImage'))}</span><input type="file" name="talking" accept="image/png,image/webp"></label>`}
    <p class="err" role="alert" hidden></p>
    <button class="btn primary" type="submit">${h(t('production.save'))}</button>
  </form>`;
  dialog.setAttribute('aria-label',t(create ? 'production.create' : 'production.upload'));
  const form=dialog.querySelector('form'), err=form.querySelector('p.err');
  let chosen=null, round=0;
  const variants = () => {
    const raw = form.direction.value.trim().toLocaleLowerCase();
    const requested = /панд|panda/.test(raw)?'panda':/енот|raccoon/.test(raw)?'raccoon':/робот|телевиз|tv|robot/.test(raw)?'tv':'';
    const palette = /зел|спокой|green|calm/.test(raw)?1:/фиол|purple/.test(raw)?2:/син|blue|tech|тех/.test(raw)?3:/роз|pink/.test(raw)?4:0;
    const types=productionCatalog.types;
    const accessory=/очк|glass/.test(raw)?'glasses':/науш|headphone/.test(raw)?'headphones':/кеп|cap|hat/.test(raw)?'cap':'';
    const offset=Math.max(0,round-1);
    const designs=types.map((type,i)=>({type:requested || type,palette:(palette+offset+i)%productionCatalog.palettes.length,accessory}));
    chosen=designs[0];
    const group=form.querySelector('.presenter-variants');
    group.innerHTML=designs.map((design,i)=>`<button type="button" data-variant="${i}" aria-pressed="${i===0}">${presenterPreview(design)}<span>${h(t('production.'+design.type))}</span></button>`).join('');
    form.querySelector('.presenter-test-art').innerHTML=presenterPreview(chosen);
    group.onclick = event => {
      const b=event.target.closest('[data-variant]'); if(!b) return;
      chosen=designs[+b.dataset.variant];
      group.querySelectorAll('button').forEach(button=>button.setAttribute('aria-pressed',String(button===b)));
      form.querySelector('.presenter-test-art').innerHTML=presenterPreview(chosen);
    };
  };
  if (create) {
    variants();
    form.querySelector('[data-pres-roll]').onclick=()=>{round++;variants();};
  }
  form.querySelector('[data-pres-close]').onclick=()=>dialog.close();
  dialog.addEventListener('close',()=>dialog.remove(),{once:true});
  form.onsubmit=async event=>{
    event.preventDefault();
    const btn=form.querySelector('[type=submit]');
    btn.disabled=true;err.hidden=true;
    try {
      const images=create?[]:await Promise.all([form.base.files[0],form.talking.files[0]].filter(Boolean).map(file=>productionFile(file,10)));
      const card=await api('/api/library',{method:'POST',body:{kind:'character',title:form.elements.namedItem('title').value.trim(),images,...(create?{presenter:chosen,notes:form.direction.value.trim()}:{})}});
      productionCatalog.presenters.push(card);
      const p=productionDraft(id).presenter;
      p.source='library';p.id=card.id;saveProductionDraft(id);
      dialog.close();redrawProduction(id,'presenter.id');TVH.emit('production:library',card);
    } catch(error) {err.textContent=error.message;err.hidden=false;}
    finally {btn.disabled=false;}
  };
  document.body.append(dialog);dialog.showModal();
}
document.addEventListener('click', event => {
  const remove=event.target.closest('[data-remove-recording]');
  if (remove) {
    const id=remove.closest('[data-production]').dataset.production;
    const d=productionDraft(id), lang=remove.dataset.removeRecording;
    URL.revokeObjectURL(d.previewUrls[lang]); delete d.previewUrls[lang]; delete d.recordings[lang];
    redrawProduction(id);
    return;
  }
  const button=event.target.closest('[data-presenter-dialog]');
  if (!button) return;
  const box=button.closest('[data-production]');
  presenterDialog(box.dataset.production,button.dataset.presenterDialog).catch(error=>productionError(box,error.message));
});
