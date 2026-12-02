import { LOOKS, localize, storyLanguages } from './story.mjs';

export const PRESENTER_TYPES = ['panda', 'raccoon', 'tv'];
export const PRESENTER_ACTIONS = ['auto', 'explain', 'point', 'react', 'off'];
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
  if (source !== 'none') presenter.staging = view.staging === 'corner' ? 'corner' : 'scene';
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

export function presenterInScene(presenter, index, length, action) {
  if (!presenter || presenter.source === 'none' || action === 'off') return false;
  if (PRESENTER_ACTIONS.includes(action) && action !== 'auto') return true;
  if (presenter.placement === 'all') return true;
  if (presenter.placement === 'selected') return !!presenter.scenes?.includes(index + 1);
  return index === 0 || index === length - 1;
}

export function sceneCard(scene, fallback) {
  const card = scene.card || {};
  const short = (value, limit) => typeof value === 'string' ? value.trim().slice(0, limit) : '';
  return { title: short(card.title, 64) || short(scene.say, 64) || short(fallback, 64),
    kicker: short(card.kicker, 28), detail: short(card.detail, 110), visual: sceneVisual(card.visual),
    items: Array.isArray(card.items) ? card.items.map(text => short(text, 45)).filter(Boolean).slice(0, 4) : [] };
}

// Each visual carries the evidence to draw, independently of the selected look.
export function sceneVisual(raw) {
  const clean = (value, limit) => typeof value === 'string' ? value.trim().slice(0, limit) : '';
  const type = raw?.type;
  const value = clean(raw?.value, 20);
  const label = clean(raw?.label, 70);
  const lines = Array.isArray(raw?.lines) ? raw.lines.map(line => clean(line, 72)).filter(Boolean).slice(0, 4) : [];
  if (type === 'metric' && value && label) return { type, value, label };
  if (type === 'code' && lines.length) return { type, lines, label };
  if (type === 'flow' && lines.length >= 2) return { type, lines, branch: raw.branch === true && lines.length === 3 };
  if (type === 'compare' && lines.length === 2) return { type, lines };
  if (type === 'statement' && value) return { type, value, label };
  return null;
}

export function templateReview(story, brief = {}) {
  const look = LOOKS[brief.look]?.template ? brief.look : story?.look;
  if (!LOOKS[look]?.template) return [];
  const scenes = story?.scenes ?? [];
  const languages = brief.production && brief.languages?.length ? brief.languages : storyLanguages(story);
  const review = [];
  for (const lang of languages) {
    const visuals = scenes.map(scene => sceneVisual(localize(scene.card?.visual, lang)));
    const missing = visuals.flatMap((visual, i) => visual ? [] : [i + 1]);
    if (missing.length) review.push({ code: 'missing', lang, scenes: missing });
    const types = new Set(visuals.filter(Boolean).map(visual => visual.type));
    if (scenes.length >= 6 && types.size < 3) review.push({ code: 'variety', lang });
  }
  return review;
}
