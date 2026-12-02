// Handoff API: export an approved brief as a package for Claude Code or Codex, show the prompt, run Codex CLI on a job.
//   GET  /api/handoff/status                     { codex: { cli, version }, claude: { cli }, studio }
//   GET  /api/handoff/prompt?jobId=&target=      { prompt }
//   POST /api/handoff/export { jobId, target, open? }   { dir, files, prompt, studio, docs, opened? }   (open: true | 'codex' | 'folder')
//   POST /api/handoff/run    { jobId, target }   codex: brief.engine = 'codex' + startCodexCli; claude: brief.engine = 'session' (the chat session takes it)
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { STUDIO, getJob, saveJob, setStatus, jobDir, readJson, writeJson } from './jobs.mjs';
import { HAS_CODEX_CLI, TARGETS, codexStatus, validCodexModel, buildPrompt, exportPackage, startCodexCli, openInCodexDesktop, openFolder } from '../lib/handoff.js';

const HAS_CLAUDE_CLI = !spawnSync(process.platform === 'win32' ? 'where' : 'which', ['claude'], { windowsHide: true }).status;
const bad = (message, code) => Object.assign(new Error(message), { code });

function need(jobId, target, targets = TARGETS) {
  if (!/^[\w-]+$/.test(String(jobId || ''))) throw bad('Bad job id', 'bad_id');
  if (!targets.includes(target)) throw bad(`target must be one of: ${targets.join(', ')}`, 'bad_target');
  const job = getJob(jobId);
  if (!job || !existsSync(path.join(jobDir(jobId), 'brief.json'))) throw bad('No such job', 'job_not_found');
  return job;
}
function setEngine(id, engine, codexModel) {
  const file = path.join(jobDir(id), 'brief.json'), brief = readJson(file) || {};
  brief.engine = engine;
  if (codexModel) brief.codexModel = codexModel;
  writeJson(file, brief);
  const job = getJob(id); job.brief = { ...(job.brief || {}), engine, ...(codexModel ? { codexModel } : {}) }; delete job.notice; saveJob(job);
}
const lastFeedback = job => ['revise', 'error'].includes(job.status) ? job.feedback?.at(-1)?.text : undefined;

export async function route({ res, url, p, M, send, body, running, onReady }) {
  if (!p.startsWith('/api/handoff')) return false;
  if (M === 'GET' && p === '/api/handoff/status') return send(res, 200, { codex: codexStatus(), claude: { cli: HAS_CLAUDE_CLI }, studio: STUDIO }), true;
  if (M === 'GET' && p === '/api/handoff/prompt') {
    const id = url.searchParams.get('jobId'), target = url.searchParams.get('target') || 'codex', job = need(id, target);
    return send(res, 200, { prompt: buildPrompt(target, { id, feedback: lastFeedback(job) }) }), true;
  }
  if (M === 'POST' && p === '/api/handoff/export') {
    const b = await body(), job = need(b.jobId, b.target), out = exportPackage({ id: b.jobId, target: b.target, feedback: lastFeedback(job) });
    // Codex Desktop works in the studio folder (AGENTS.md, bridge, episodes): that is the project to open; the package sits inside it
    if (b.open) out.opened = b.open !== 'folder' && b.target === 'codex' ? openInCodexDesktop(STUDIO) : openFolder(out.dir);
    return send(res, 200, out), true;
  }
  if (M === 'POST' && p === '/api/handoff/run') {
    const b = await body(), job = need(b.jobId, b.target), id = b.jobId;
    if (running.has(id) || ['storyboarding', 'rendering'].includes(job.status)) throw bad('This job is being worked on right now', 'busy');
    if (!['brief', 'revise', 'error'].includes(job.status)) throw bad('This project already has a storyboard', 'busy');
    if (b.target === 'codex') {
      if (!HAS_CODEX_CLI) throw bad('Codex CLI is not installed: export the brief and open it in Codex Desktop instead', 'no_codex');
      if (b.codexModel && !validCodexModel(b.codexModel)) throw bad('Unknown Codex model', 'bad_model');
      setEngine(id, 'codex', b.codexModel);
      startCodexCli(id, lastFeedback(job), { running, onReady });
    } else {   // the headless Claude CLI run stays in app/server.mjs; here the job is only given to the chat session (bridge wait)
      setEngine(id, 'session');
      if (job.status === 'error') setStatus(id, existsSync(path.join(jobDir(id), 'story.json')) ? 'storyboard' : 'brief', 'Передано Claude в чате', { error: null });
    }
    return send(res, 200, { ...getJob(id), running: running.has(id) }), true;
  }
  return send(res, 404, { error: 'not found' }), true;
}
