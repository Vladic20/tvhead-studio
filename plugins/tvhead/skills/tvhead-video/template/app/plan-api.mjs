// Planning API (3.0): idea → angles → refine → brief, on free OpenRouter models (lib/ideation.js). Plans are plans/<id>/plan.json.
//   GET  /api/ideation/status · GET /api/plans · GET /api/plans/<id>
//   POST /api/plans { ...input, uiLang, fresh?, manual? } · /api/plans/auto · /api/plans/<id>/more|choose|refine|brief|sent|cancel|delete
// LLM rounds run in the background: the route answers at once with status 'ideating' / 'refining' and the UI polls the plan.
import { existsSync } from 'node:fs';
import path from 'node:path';
import { ID_RE, plansDir, createPlan, readPlan, savePlan, listPlans, deletePlan, runIdeate, runRefine, chooseAngle, planBrief, emptyAngle, normalizeInput, knownModels, discoverModels, lastAnswer } from '../lib/ideation.js';

const tasks = new Map();   // plan id → { ctrl } while a round is running
const BUSY = ['ideating', 'refining'];
const fail = (message, code) => Object.assign(new Error(message), { code });
const hasKey = () => !!process.env.OPENROUTER_API_KEY;
const needKey = () => { if (!hasKey()) throw fail('No OPENROUTER_API_KEY: add it to the studio .env (free key from openrouter.ai/keys) and restart the app', 'no_key'); };

const alive = pid => { try { process.kill(pid, 0); return true; } catch { return false; } };
function load(id) {   // a round that died with its server must not look busy forever (another running studio or the CLI may own it: check its pid)
  const plan = readPlan(id), pid = plan?.progress?.pid;
  if (plan && BUSY.includes(plan.status) && !tasks.has(plan.id) && (pid === process.pid || !pid || !alive(pid)) && Date.now() - Date.parse(plan.updatedAt) > 5000) {
    Object.assign(plan, { status: 'error', progress: null, error: { message: 'The round was interrupted (the app was restarted)', code: 'interrupted' } }); savePlan(plan);
  }
  return plan;
}
const light = p => ({ id: p.id, createdAt: p.createdAt, updatedAt: p.updatedAt, status: p.status, idea: String(p.input?.idea || '').slice(0, 160), format: p.input?.format, duration: p.input?.duration, languages: p.input?.languages,
  chosen: p.chosen, title: p.angle?.title || '', rounds: p.rounds?.length || 0, jobId: p.jobId || null, auto: !!p.auto, error: p.error?.code || null });
const idle = plan => { if (BUSY.includes(plan.status)) throw fail('This plan is busy with a round: wait or cancel it', 'busy'); return plan; };

// runs steps(plan, opts, stage) without blocking the request; progress goes into plan.progress for the polling UI
function background(plan, status, kind, steps) {
  const ctrl = new AbortController(), task = { ctrl }, before = BUSY.includes(plan.status) || plan.status === 'error' ? 'angles' : plan.status;
  tasks.set(plan.id, task);
  Object.assign(plan, { status, error: null, progress: { kind, stage: kind === 'auto' ? 'ideate' : kind, model: null, attempt: 0, startedAt: new Date().toISOString(), pid: process.pid } }); savePlan(plan);
  const mine = () => tasks.get(plan.id) === task && existsSync(path.join(plansDir(), plan.id, 'plan.json'));
  const stage = s => { if (mine()) { plan.progress = { ...plan.progress, stage: s, model: null }; savePlan(plan); } };
  const opts = { signal: ctrl.signal, onAttempt: a => { if (mine()) { plan.progress = { ...plan.progress, model: a.model, attempt: (plan.progress.base || 0) + a.attempt }; savePlan(plan); } } };
  (async () => {
    try { await steps(plan, opts, stage); plan.error = null; }
    catch (e) {
      if (e.code === 'cancelled') plan.status = before;
      else Object.assign(plan, { status: 'error', error: { message: e.message, code: e.code || 'error', tried: e.tried } });
    }
    plan.progress = null;
    if (mine()) savePlan(plan);
    if (tasks.get(plan.id) === task) tasks.delete(plan.id);
  })();
  return plan;
}
const ideateRound = (plan, fresh) => background(plan, 'ideating', 'ideate', async (p, o) => { await runIdeate(p, { ...o, fresh }); p.status = 'angles'; });

export async function init() { discoverModels().catch(() => {}); }
export function dispose() { for (const t of tasks.values()) t.ctrl.abort(); tasks.clear(); }

export async function route({ res, p, M, send, body }) {
  if (p === '/api/ideation/status' && M === 'GET') return send(res, 200, { key: hasKey(), models: knownModels(), lastModel: lastAnswer.served || lastAnswer.model, busy: tasks.size }), true;
  if (!p.startsWith('/api/plans')) return false;
  if (p === '/api/plans' && M === 'GET') return send(res, 200, listPlans().map(x => light(load(x.id) || x))), true;
  if (p === '/api/plans' && M === 'POST') {
    const b = await body(), input = normalizeInput(b);
    if (!input.idea) throw fail('Write the idea first', 'no_idea');
    if (b.manual) { const plan = createPlan(input); plan.angle = emptyAngle(input); plan.chosen = 'manual'; return send(res, 200, savePlan(plan)), true; }
    needKey();
    return send(res, 200, ideateRound(createPlan(input), !!b.fresh)), true;
  }
  if (p === '/api/plans/auto' && M === 'POST') {   // ideate → the recommended angle → one refine pass → brief
    const b = await body(), input = normalizeInput(b);
    if (!input.idea) throw fail('Write the idea first', 'no_idea');
    needKey();
    const plan = background(createPlan(input, undefined, { auto: true }), 'ideating', 'auto', async (pl, o, stage) => {
      await runIdeate(pl, { ...o, fresh: !!b.fresh });
      const r = pl.rounds.at(-1).result; chooseAngle(pl, r.recommended?.id || r.angles[0].id);
      stage('refine'); pl.progress.base = pl.progress.attempt;
      try { await runRefine(pl, '', { ...o, fresh: !!b.fresh }); } catch (e) { if (e.code === 'cancelled') throw e; pl.autoNote = 'refine_skipped'; }   // the first-pass angle is still a plan
      planBrief(pl); pl.status = 'brief';
    });
    return send(res, 200, plan), true;
  }
  const m = p.match(/^\/api\/plans\/([^/]+)(?:\/(\w+))?$/);
  if (!m) return false;
  const [, id, action] = m;
  if (!ID_RE.test(id)) return send(res, 400, { error: 'Bad plan id', code: 'bad_id' }), true;
  const plan = load(id);
  if (!plan) return send(res, 404, { error: 'No such plan', code: 'plan_not_found' }), true;
  if (M === 'GET' && !action) return send(res, 200, plan), true;
  if (M !== 'POST') return false;
  if (action === 'delete') { tasks.get(id)?.ctrl.abort(); tasks.delete(id); return send(res, 200, { ok: deletePlan(id) }), true; }
  if (action === 'cancel') {
    const t = tasks.get(id);
    if (t) { t.ctrl.abort(); for (let i = 0; i < 40 && tasks.has(id); i++) await new Promise(r => setTimeout(r, 25)); }
    return send(res, 200, load(id) || plan), true;
  }
  const b = await body();
  if (action === 'more') { needKey(); return send(res, 200, ideateRound(idle(plan), true)), true; }
  if (action === 'choose') {
    idle(plan); chooseAngle(plan, String(b.angleId || b.angle?.id || ''), b.angle);
    Object.assign(plan, { status: 'angles', error: null, brief: null });
    return send(res, 200, savePlan(plan)), true;
  }
  if (action === 'refine') {
    needKey(); idle(plan);
    if (b.angle) chooseAngle(plan, plan.chosen || String(b.angle.id || 'manual'), b.angle);
    if (!plan.angle) throw fail('Choose an angle first', 'no_angle');
    return send(res, 200, background(plan, 'refining', 'refine', async (pl, o) => { await runRefine(pl, b.notes, { ...o, fresh: !!b.fresh }); pl.status = 'angles'; pl.brief = null; })), true;
  }
  if (action === 'brief') {
    idle(plan);
    if (b.angle) chooseAngle(plan, plan.chosen || String(b.angle.id || 'manual'), b.angle);
    const ov = b.overrides && typeof b.overrides === 'object' ? b.overrides : {}, keep = {};
    for (const k of ['look', 'format', 'duration', 'languages', 'notes', 'references', 'pack', 'arc', 'captions', 'music', 'voices', 'library', 'castIdeas', 'worldIdeas']) if (ov[k] !== undefined) keep[k] = ov[k];
    if (Object.keys(keep).length) plan.input = normalizeInput({ ...plan.input, ...keep });
    planBrief(plan, { hookLine: ov.hookLine, ending: ov.ending, engine: ov.engine, autoRender: ov.autoRender });
    Object.assign(plan, { status: plan.jobId ? 'sent' : 'brief', error: null });
    return send(res, 200, savePlan(plan)), true;
  }
  if (action === 'sent') {
    if (!ID_RE.test(String(b.jobId || ''))) throw fail('Bad job id', 'bad_id');
    Object.assign(plan, { jobId: String(b.jobId), status: 'sent' });
    return send(res, 200, savePlan(plan)), true;
  }
  return false;
}
