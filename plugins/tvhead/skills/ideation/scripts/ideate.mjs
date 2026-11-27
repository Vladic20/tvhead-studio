#!/usr/bin/env node
// Plan a video idea on free OpenRouter models, from the terminal. Uses the studio's own lib/ideation.js and its plan store,
// so every plan made here also shows up in the app's Plan tab.
//   node ideate.mjs ideate "<idea>" [--format 9:16] [--duration 60] [--lang ru|en|ru,en] [--look auto] [--notes "..."] [--ui ru|en] [--fresh]
//   node ideate.mjs more <planId>                                  another round of angles
//   node ideate.mjs refine <planId> --angle <id> [--notes "..."]   improve one angle (repeatable)
//   node ideate.mjs brief <planId> [--angle <id>]                  the final brief for POST /api/jobs
//   node ideate.mjs list | show <planId> | models | prompts [--write]
// Studio: --studio <dir>, else TVHEAD_STUDIO, else ~/tvhead-studio. The key is OPENROUTER_API_KEY from the studio .env.
import { existsSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import os from 'node:os';
import path from 'node:path';

const argv = process.argv.slice(2), flags = {}, pos = [];
for (let i = 0; i < argv.length; i++) {
  if (!argv[i].startsWith('--')) { pos.push(argv[i]); continue; }
  const k = argv[i].slice(2); flags[k] = argv[i + 1] === undefined || argv[i + 1].startsWith('--') ? true : argv[++i];
}
const [cmd, arg] = pos;
const die = (msg, code = 1) => { console.error(msg); process.exit(code); };
if (!cmd || flags.help) die(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 9).map(l => l.replace(/^\/\/ ?/, '')).join('\n'), cmd ? 0 : 1);

const studio = path.resolve(typeof flags.studio === 'string' ? flags.studio : process.env.TVHEAD_STUDIO || path.join(os.homedir(), 'tvhead-studio'));
const lib = path.join(studio, 'lib', 'ideation.js');
if (!existsSync(lib)) die(`No studio with lib/ideation.js at ${studio}. Run the tvhead-video bootstrap (scripts/bootstrap.sh) or pass --studio <dir>.`);
const envFile = path.join(studio, '.env');   // the same loader as the app: the key never leaves the process
if (existsSync(envFile)) for (const line of readFileSync(envFile, 'utf8').split(/\r?\n/)) {
  const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/); if (m && !process.env[m[1]]) process.env[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
}
try { await import(pathToFileURL(path.join(studio, 'lib', 'net.mjs')).href); } catch {}   // HTTPS_PROXY support
const I = await import(pathToFileURL(lib).href);
const print = o => console.log(JSON.stringify(o, null, 2));
const note = a => { if (!flags.quiet) console.error(`asking ${a.model} (attempt ${a.attempt})…`); };
const opts = { onAttempt: note, fresh: !!flags.fresh };
const need = id => { const p = I.readPlan(String(id || ''), studio); if (!p) die(`No plan "${id}" in ${I.plansDir(studio)}. See: ideate.mjs list`); return p; };
const pickAngle = plan => {
  const id = typeof flags.angle === 'string' ? flags.angle : plan.chosen || plan.rounds.filter(r => r.kind === 'ideate').at(-1)?.result?.recommended?.id;
  if (!id) die('This plan has no angles yet: run "ideate" first or pass --angle <id>.');
  if (plan.chosen !== id || !plan.angle) I.chooseAngle(plan, id);
  return plan;
};
async function looks() {   // the looks the studio can draw, so the model suggests a real one
  const out = [];
  try { const { LOOKS } = await import(pathToFileURL(path.join(studio, 'lib', 'story.mjs')).href); for (const [id, l] of Object.entries(LOOKS)) out.push({ id, label: l.label }); } catch {}
  try { const { MOTION_STYLES } = await import(pathToFileURL(path.join(studio, 'app', 'motion.mjs')).href); for (const [id, l] of Object.entries(MOTION_STYLES)) out.push({ id, label: l.label, family: 'motion' }); } catch {}
  return out;
}
const round = (plan, r) => ({ planId: plan.id, status: plan.status, model: r.served || r.model, attempts: r.attempts, cached: r.cached, ms: r.ms, ...r.result });

try {
  if (cmd === 'ideate') {
    if (!arg) die('Usage: ideate.mjs ideate "<idea>" [--format 9:16 --duration 60 --lang ru --look auto]');
    const langs = String(flags.lang || 'en').split(',').map(s => s.trim()).filter(l => l === 'ru' || l === 'en');
    const plan = I.createPlan({ idea: arg, format: flags.format, duration: flags.duration, languages: langs.length ? langs : ['en'], look: typeof flags.look === 'string' ? flags.look : 'auto',
      notes: typeof flags.notes === 'string' ? flags.notes : '', uiLang: flags.ui === 'ru' || flags.ui === 'en' ? flags.ui : langs[0] || 'en', looks: await looks() }, studio);
    try { await I.runIdeate(plan, opts); } catch (e) { Object.assign(plan, { status: 'error', error: { message: e.message, code: e.code || 'error' } }); I.savePlan(plan, studio); throw e; }
    plan.status = 'angles'; I.savePlan(plan, studio); print(round(plan, plan.rounds.at(-1)));
  } else if (cmd === 'more') {
    const plan = need(arg); await I.runIdeate(plan, { ...opts, fresh: true }); Object.assign(plan, { status: 'angles', error: null }); I.savePlan(plan, studio); print(round(plan, plan.rounds.at(-1)));
  } else if (cmd === 'refine') {
    const plan = pickAngle(need(arg)); await I.runRefine(plan, typeof flags.notes === 'string' ? flags.notes : '', opts);
    Object.assign(plan, { status: 'angles', error: null, brief: null }); I.savePlan(plan, studio); print(round(plan, plan.rounds.at(-1)));
  } else if (cmd === 'brief') {
    const plan = pickAngle(need(arg)); I.planBrief(plan); Object.assign(plan, { status: plan.jobId ? 'sent' : 'brief', error: null }); I.savePlan(plan, studio); print({ planId: plan.id, brief: plan.brief });
  } else if (cmd === 'show') print(need(arg));
  else if (cmd === 'list') print(I.listPlans(studio).map(p => ({ id: p.id, status: p.status, idea: p.input.idea.slice(0, 100), chosen: p.chosen, rounds: p.rounds.length, jobId: p.jobId, updatedAt: p.updatedAt })));
  else if (cmd === 'models') print({ key: !!process.env.OPENROUTER_API_KEY, models: await I.modelChain({ maxAttempts: 40 }) });
  else if (cmd === 'prompts') {
    const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'prompts');
    for (const kind of ['ideate', 'refine']) { if (flags.write) { mkdirSync(dir, { recursive: true }); writeFileSync(path.join(dir, `${kind}.md`), I.promptDoc(kind)); console.error(`wrote ${path.join(dir, `${kind}.md`)}`); } else console.log(I.promptDoc(kind)); }
  } else die(`Unknown command "${cmd}". Try --help.`);
} catch (e) {
  print({ error: e.message, code: e.code || 'error', ...(e.tried ? { tried: e.tried } : {}) });
  process.exit(e.code === 'no_key' ? 2 : 1);
}
