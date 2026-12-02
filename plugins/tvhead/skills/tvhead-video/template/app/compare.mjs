// Compare editing templates using a finished storyboard's timing and text.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { getJob, jobDir, readJson, STUDIO, setStatus, writeJson } from './jobs.mjs';
import { LOOKS, localize, resolveTheme, storyLanguages } from '../lib/story.mjs';
import { PRESENTER_PALETTES, presenterInScene, sceneCard } from '../lib/production.mjs';
import { renderStills } from '../lib/frames.mjs';

export const VARIANTS = [
  { id: 'dot', look: 'one-dot', presenter: { source: 'none' } },
  { id: 'panda', look: 'word-stack', presenter: { source: 'builtin', design: { type: 'panda', palette: 0 }, placement: 'bookends', staging: 'scene' } },
  { id: 'poster', look: 'street-poster', presenter: { source: 'none' } },
];
const bad = (code, message) => Object.assign(new Error(message), { code });
const active = new Map();

export function readComparison(job) {
  if (job?.status !== 'storyboard' || job.brief?.family === 'motion') {
    throw bad('compare_unavailable', 'An integrated storyboard is required.');
  }
  const dir = jobDir(job.id), brief = readJson(path.join(dir, 'brief.json')) || job.brief || {};
  const story = readJson(path.join(dir, 'story.json'));
  if (!story?.scenes?.length) throw bad('compare_unavailable', 'An integrated storyboard is required.');
  const lang = brief.production && brief.languages?.length ? brief.languages[0] : storyLanguages(story)[0];
  let timeline;
  try {
    const source = readFileSync(path.join(dir, 'build', lang, 'timeline.js'), 'utf8');
    timeline = JSON.parse(source.split('window.TL = ')[1].replace(/;\s*$/, ''));
  } catch {
    throw bad('compare_unavailable', 'Create the storyboard frames before comparing.');
  }
  if (timeline.scenes?.length !== story.scenes.length) throw bad('compare_unavailable', 'Refresh the storyboard before comparing.');
  const version = createHash('sha256').update(JSON.stringify([4, lang, story, timeline, brief.production])).digest('hex').slice(0, 20);
  return { id: job.id, dir, brief, story, timeline, lang, version };
}

export function previewTimeline({ story, timeline, brief, lang }, variant) {
  const { world, format, duration, captions, subs } = timeline;
  return {
    world, format, duration, captions, subs, lang,
    look: variant.look,
    template: LOOKS[variant.look].template,
    theme: resolveTheme(null, variant.look),
    scripts: [],
    finish: brief.production?.finish || { cta: false },
    presenter: variant.presenter.design ? { staging: variant.presenter.staging, design: { ...variant.presenter.design, colors: PRESENTER_PALETTES[variant.presenter.design.palette] } } : null,
    scenes: timeline.scenes.map((scene, index, scenes) => ({
      index, from: scene.from, to: scene.to, transition: scene.transition,
      card: sceneCard(localize(story.scenes[index], lang), localize(story.title, lang)),
      presenterAction: story.scenes[index].presenterAction,
      presenter: presenterInScene(variant.presenter, index, scenes.length, story.scenes[index].presenterAction),
      presenterSpeech: scene.presenterSpeech || [],
    })),
  };
}

function frameLocation(snapshot, variant, scene) {
  const relative = ['build', 'compare', snapshot.version, variant.id, String(scene)].join('/');
  return {
    output: path.join(snapshot.dir, relative),
    url: '/files/episodes/' + snapshot.id + '/' + relative + '/s_000.png',
  };
}

async function renderComparison(snapshot, scene) {
  const commonScene = snapshot.timeline.scenes[scene];
  const time = commonScene.from + (commonScene.to - commonScene.from) * .56;
  const engine = path.join(STUDIO, 'engine');
  const results = [];
  for (const variant of VARIANTS) {
    const { output, url } = frameLocation(snapshot, variant, scene);
    if (!existsSync(path.join(output, 's_000.png'))) {
      mkdirSync(output, { recursive: true });
      const tl = previewTimeline(snapshot, variant), data = path.join(output, 'timeline.js');
      writeFileSync(data, 'window.TL = ' + JSON.stringify(tl) + ';');
      const tlRel = path.relative(engine, data).split(path.sep).join('/');
      await renderStills({ root: STUDIO, tlRel, times: [time], outDir: output, dsf: 1, world: tl.world });
    }
    results.push({ id: variant.id, look: variant.look, presenter: variant.presenter.source, url });
  }
  return { version: snapshot.version, scene, count: snapshot.story.scenes.length, time, format: snapshot.timeline.format, variants: results };
}

export async function compareScene(id, scene, running) {
  if (running.has(id)) throw bad('busy', 'The storyboard is being updated.');
  const snapshot = readComparison(getJob(id));
  if (!Number.isInteger(scene) || !snapshot.timeline.scenes[scene]) throw bad('compare_scene', 'Choose a scene in the storyboard.');
  const pending = active.get(id);
  if (pending) {
    if (pending.version === snapshot.version && pending.scene === scene) return pending.result;
    throw bad('compare_busy', 'A different comparison is already in progress.');
  }
  const result = renderComparison(snapshot, scene);
  active.set(id, { version: snapshot.version, scene, result });
  try { return await result; }
  finally { active.delete(id); }
}

export function chooseComparison(id, body, running) {
  if (running.has(id)) throw bad('busy', 'The storyboard is being updated.');
  const snapshot = readComparison(getJob(id));
  const variant = VARIANTS.find(option => option.id === body.variant);
  if (!variant) throw bad('compare_scene', 'Choose a comparison variant.');
  if (body.version !== snapshot.version) throw bad('compare_stale', 'The storyboard changed. Refresh comparison frames.');
  if (!Number.isInteger(body.scene) || !snapshot.timeline.scenes[body.scene] ||
      !existsSync(path.join(frameLocation(snapshot, variant, body.scene).output, 's_000.png'))) {
    throw bad('compare_stale', 'Render the selected scene before applying this look.');
  }
  const brief = {
    ...snapshot.brief,
    look: variant.look,
    theme: LOOKS[variant.look].theme,
    production: {
      narration: { mode: 'fish' },
      ...snapshot.brief.production,
      useTemplateTheme: true,
      presenter: variant.presenter,
    },
  };
  writeJson(path.join(snapshot.dir, 'brief.json'), brief);
  return setStatus(id, 'storyboarding', brief.uiLang === 'ru' ? 'Применяю вариант к раскадровке' : 'Applying variant to storyboard', { brief });
}
