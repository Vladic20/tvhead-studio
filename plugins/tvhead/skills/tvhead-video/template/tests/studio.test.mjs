import assert from 'node:assert/strict';
import test from 'node:test';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { buildPrompt, codexArgs, effectiveModel, ensureAgentsFile, validCodexModel } from '../lib/handoff.js';
import { LOOKS, resolveLook, resolveTheme, buildTimeline, estimateClip } from '../lib/story.mjs';
import { normalizeInput } from '../lib/ideation.js';
import { normalizeProduction, presenterInScene, sceneCard, templateReview } from '../lib/production.mjs';
import { previewTimeline, VARIANTS } from '../app/compare.mjs';
import { DEFAULT_VOICES } from '../lib/voice.mjs';

test('Codex uses the model selected on a job and accepts both GPT-6.2 variants', () => {
  for (const id of ['gpt-6.2-sol', 'gpt-6.2-astra']) {
    assert.equal(validCodexModel(id), true);
    const args = codexArgs({ codexModel: id });
    assert.equal(args[args.indexOf('--model') + 1], id);
    assert.equal(args.at(-1), '-');
  }
  assert.equal(validCodexModel('missing-model'), false);
  assert.equal(effectiveModel({ codexModel: 'missing-model' }), effectiveModel());
});

test('export preserves local AGENTS instructions and still provisions them in a new studio', t => {
  const studio = mkdtempSync(path.join(tmpdir(), 'tvhead-agents-'));
  t.after(() => rmSync(studio, { recursive: true, force: true }));
  const file = ensureAgentsFile(studio);
  assert.match(readFileSync(file, 'utf8'), /storyboard/);
  writeFileSync(file, 'Local studio instructions');
  ensureAgentsFile(studio);
  assert.equal(readFileSync(file, 'utf8'), 'Local studio instructions');
});

test('a standard Codex brief preserves the chosen style and voices', () => {
  const brief = { look: 'signal', format: '9:16', languages: ['ru'], voices: { ru: 'custom-fish-voice' } };
  const prompt = buildPrompt('codex', { id: 'preview-job', brief });
  assert.match(prompt, /"look": "signal"/);
  assert.match(prompt, /"voice": {"ru":"custom-fish-voice"}/);
  assert.match(prompt, /1080×1920/);
  assert.match(prompt, /look-signal/);
  const hostPrompt = buildPrompt('codex', { id: 'preview-job', brief, hostPreview: true });
  assert.match(hostPrompt, /Studio host will validate the story/);
  assert.doesNotMatch(hostPrompt, /Look at the contact sheet/);
});

test('the new looks have distinct palettes and an example that reads through the normal story entry point', () => {
  for (const look of ['editorial', 'signal']) {
    const example = JSON.parse(readFileSync(new URL('../episodes/look-' + look + '/story.json', import.meta.url), 'utf8'));
    assert.equal(resolveLook(example.look), look);
    assert.equal(LOOKS[look].theme, look);
    assert.notEqual(resolveTheme(null, look).paper, resolveTheme(null, 'doodle').paper);
    assert.ok(example.scenes.length);
  }
  assert.equal(DEFAULT_VOICES.ru, '48ec28a45588422b977a86460c11977f');
});

test('each editing template example supplies visuals for both languages', () => {
  for (const [look, settings] of Object.entries(LOOKS)) {
    if (!settings.template) continue;
    const example = JSON.parse(readFileSync(new URL('../episodes/look-' + look + '/story.json', import.meta.url), 'utf8'));
    assert.deepEqual(templateReview(example), [], look);
  }
});

test('presenter placement respects first/last scenes and explicit scene numbers', () => {
  const { presenter } = normalizeProduction({ presenter: { source: 'builtin', placement: 'selected',
    scenes: '1, 3 3 no 0', design: {type:'raccoon',palette:2,accessory:'glasses'} } });
  assert.deepEqual(presenter.scenes,[1,3]);
  assert.deepEqual([0,1,2,3].map(i=>presenterInScene(presenter,i,4)),[true,false,true,false]);
  assert.deepEqual([0,1,2,3].map(i=>presenterInScene({...presenter,placement:'bookends'},i,4)),[true,false,false,true]);
  assert.equal(presenter.design.accessory,'glasses');
  assert.equal(presenter.staging, 'scene');
  assert.equal(normalizeProduction({ presenter: { source: 'library', staging: 'corner' } }).presenter.staging, 'corner');
});

test('scene action overrides placement without changing voice or captions', () => {
  const view = { source: 'builtin', placement: 'bookends' };
  const actions = ['explain', 'off', 'point', 'react', 'auto'];
  const presenterScenes = actions.map((action, i) => presenterInScene(view, i, actions.length, action));
  assert.deepEqual(presenterScenes, [true, false, true, true, true]);
  assert.equal(presenterInScene(view, 0, 5, 'off'), false);
  assert.equal(presenterInScene({ source: 'none' }, 0, 5, 'point'), false);
  assert.equal(presenterInScene(view, 1, 5, 'unknown'), false);
  const story = { captions: true, scenes: actions.map(presenterAction => ({ presenterAction, say: 'I can explain.' })) };
  const clips = actions.map(() => estimateClip('I can explain.'));
  const tl = buildTimeline(story, clips, { lang: 'en', assetBase: '', presenterScenes });
  assert.equal(tl.scenes[1].presenter, undefined);
  assert.equal(tl.scenes[1].presenterAction, 'off');
  assert.equal(tl.scenes[2].presenterAction, 'point');
  assert.equal(tl.voice.length, actions.length);
  assert.equal(tl.subs.length, actions.length);
});

test('silent narration preserves card timing and captions without a voice track or mouth cues', () => {
  const story = { look: 'word-stack', captions:true, scenes: [{say:'One step at a time.'}] };
  const ctx = {lang:'en', assetBase:'', format:'9:16', cards:story.scenes.map(s=>sceneCard(s,'Topic')),
    presenterScenes:[true], presenterMuted:true};
  const tl = buildTimeline(story,[{...estimateClip(story.scenes[0].say),silent:true}],ctx);
  assert.equal(tl.template,'stack');
  assert.equal(tl.scenes[0].card.title,'One step at a time.');
  assert.equal(tl.scenes[0].presenter,true);
  assert.deepEqual(tl.scenes[0].presenterSpeech,[]);
  assert.deepEqual(tl.voice,[]);
  assert.ok(tl.subs.length>0);
});

test('a recording plays once and aligns scene boundaries with the supplied recording timeline', () => {
  const tl = buildTimeline({scenes:[{say:'First'},{say:'Second'}]},
    [{to:1.6,dur:1.6,words:[['First',.3]],speech:[[.3,1.4]],silent:true},
      {to:3.3,dur:1.7,words:[['Second',0]],speech:[[0,1.4]],silent:true}],
    {lang:'en',assetBase:'',recording:{file:'voice.wav',start:.3,dur:2.35}});
  assert.equal(tl.duration,3.3);
  assert.equal(tl.scenes[1].from,1.6);
  assert.equal(tl.subs[1].from,1.6);
  assert.equal(tl.voice.length,1);
});

test('comparison reuses the script, caption cues and each scene boundary across all three frames', () => {
  const snapshot = {
    lang: 'ru', brief: { production: { finish: { accent: '#a22377' } } },
    story: { title: { ru: 'Монтаж' }, scenes: [
      { say: { ru: 'Первое действие' }, card: { title: { ru: 'Начало' } } },
      { say: { ru: 'Второе действие' } }, { say: { ru: 'Итог' } },
    ] },
    timeline: { format: '9:16', world: { w: 720, h: 1280 }, duration: 7, captions: true,
      voice: [{ file: 'locally-uploaded.wav' }], scripts: ['episode-art.js'],
      subs: [{ from: .3, to: 1, words: [['Первое', .3]] }],
      scenes: [{ from: 0, to: 2.5 }, { from: 2.5, to: 4.25 }, { from: 4.25, to: 7 }] },
  };
  const variations = VARIANTS.map(variant => previewTimeline(snapshot,variant));
  assert.equal(variations.length,3);
  assert.deepEqual(variations.map(tl => tl.scenes.map(s => s.presenter)), [
    [false,false,false], [true,false,true], [false,false,false],
  ]);
  for (const tl of variations) {
    assert.equal(tl.duration,7);
    assert.deepEqual(tl.scenes.map(s => [s.from,s.to]), [[0,2.5],[2.5,4.25],[4.25,7]]);
    assert.deepEqual(tl.scenes.map(s => s.card.title), ['Начало','Второе действие','Итог']);
    assert.equal(tl.subs, snapshot.timeline.subs);
    assert.equal(tl.voice, undefined);
    assert.deepEqual(tl.scripts, []);
    assert.equal(tl.finish.accent,'#a22377');
  }
});


test('template review flags missing and repetitive visuals while preserving localized evidence', () => {
  const look = 'exploded-layers';
  const metric = { type: 'metric', value: '50%', label: { en: 'quota left', ru: 'лимита осталось' } };
  const flow = { type: 'flow', lines: ['Source', 'Post', 'Video'], branch: true };
  const code = { type: 'code', lines: ['name: vladic-writer'] };
  const story = { look, languages: ['en', 'ru'], scenes: Array.from({ length: 6 }, () => ({ card: { visual: metric } })) };
  story.scenes[0].card.visual = null;
  assert.deepEqual(templateReview(story).map(issue => [issue.code, issue.lang]), [
    ['missing', 'en'], ['variety', 'en'], ['missing', 'ru'], ['variety', 'ru'],
  ]);
  story.scenes[0].card.visual = flow;
  story.scenes[1].card.visual = code;
  assert.deepEqual(templateReview(story), []);
  assert.equal(sceneCard(story.scenes[0]).visual.branch, true);
});

test('plan normalization keeps long source examples and final instructions', () => {
  const idea = 'A real source example.\n'.repeat(140) + 'End with the measured result.';
  assert.equal(normalizeInput({ idea }).idea, idea);
});
