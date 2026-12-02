export const PRESENTER_TYPES = ['panda', 'raccoon', 'tv'];
export const PRESENTER_PLACEMENTS = ['bookends', 'selected', 'all'];
export const PRESENTER_PALETTES = [
  { outfit: '#ffb938', face: '#fff0d9', ink: '#24262a' },
  { outfit: '#8ec7a1', face: '#fff4df', ink: '#253541' },
  { outfit: '#c7a6fa', face: '#ffe9d5', ink: '#332a4d' },
  { outfit: '#56c3df', face: '#eafcff', ink: '#182b45' },
  { outfit: '#f19678', face: '#fff2e4', ink: '#452f44' },
];
export const NARRATION_MODES = ['fish', 'recorded', 'silent'];
export function presenterDesign(raw) {
  if (!PRESENTER_TYPES.includes(raw?.type) || !Number.isInteger(raw.palette) || !PRESENTER_PALETTES[raw.palette]) return null;
  const accessory = ['glasses', 'headphones', 'cap'].includes(raw.accessory) ? raw.accessory : '';
  return { type: raw.type, palette: raw.palette, ...(accessory ? { accessory } : {}) };
}
export function normalizeProduction(raw = {}) {
  const view = raw.presenter || {};
  const source = ['none', 'builtin', 'library'].includes(view.source) ? view.source : 'none';
  const presenter = { source, placement: PRESENTER_PLACEMENTS.includes(view.placement) ? view.placement : 'bookends' };
  const scenes = Array.isArray(view.scenes) ? view.scenes : String(view.scenes || '').split(/[,\s]+/);
  if (presenter.placement === 'selected') presenter.scenes = [...new Set(scenes.map(Number).filter(n => Number.isInteger(n) && n > 0 && n <= 120))].sort((a, b) => a - b);
  if (source === 'builtin') presenter.design = presenterDesign(view.design) || { type: 'panda', palette: 0 };
  if (source === 'library') presenter.id = String(view.id || '').slice(0, 100);
  const mode = NARRATION_MODES.includes(raw.narration?.mode) ? raw.narration.mode : 'fish';
  const finish = raw.finish || {};
  return {
    presenter, narration: { mode },
    finish: { accent: /^#[0-9a-f]{6}$/i.test(finish.accent) ? finish.accent : '',
      cta: finish.cta === true, text: String(finish.text || '').trim().slice(0, 65) },
  };
}

export function presenterInScene(presenter, index, length) {
  if (!presenter || presenter.source === 'none') return false;
  if (presenter.placement === 'all') return true;
  if (presenter.placement === 'selected') return !!presenter.scenes?.includes(index + 1);
  return index === 0 || index === length - 1;
}

export function sceneCard(scene, fallback) {
  const card = scene.card || {};
  const short = (value, limit) => typeof value === 'string' ? value.trim().slice(0, limit) : '';
  return { title: short(card.title, 64) || short(scene.say, 64) || short(fallback, 64),
    kicker: short(card.kicker, 28), detail: short(card.detail, 110),
    items: Array.isArray(card.items) ? card.items.map(text => short(text, 45)).filter(Boolean).slice(0, 4) : [] };
}
