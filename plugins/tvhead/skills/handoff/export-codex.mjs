#!/usr/bin/env node
// Export an approved studio job as a package for OpenAI Codex (and optionally run Codex CLI on it).
//   node export-codex.mjs <jobId> [--studio <dir>] [--run] [--open]
//   --studio  the studio folder (default: $TVHEAD_STUDIO or ~/tvhead-studio)
//   --run     start `codex exec` on the job: through the running app when there is one, otherwise right here (waits until Codex stops)
//   --open    open the studio folder in Codex Desktop (`codex app <studio>`), or the package folder in the file manager when that is not available
// All the logic lives in the studio's lib/handoff.js; this script only finds the studio and prints the result.
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import os from 'node:os';
import path from 'node:path';

export async function main(target, argv = process.argv.slice(2)) {
  const flag = f => argv.includes(f), si = argv.indexOf('--studio');
  const id = argv.find((a, i) => !a.startsWith('--') && (si < 0 || i !== si + 1));
  const studio = path.resolve(si >= 0 && argv[si + 1] ? argv[si + 1] : process.env.TVHEAD_STUDIO || path.join(os.homedir(), 'tvhead-studio'));
  const die = m => { console.error(`✗ ${m}`); process.exit(1); };
  if (!id || flag('--help')) die(`usage: node export-${target}.mjs <jobId> [--studio <dir>] [--run] [--open]`);
  const lib = path.join(studio, 'lib', 'handoff.js');
  if (!existsSync(lib)) die(`${lib} not found: is ${studio} a tvhead studio 3.0 folder? (run the tvhead-video bootstrap, or pass --studio)`);
  const H = await import(pathToFileURL(lib).href);
  if (typeof H.exportPackage !== 'function') die(`${lib} is the 3.0 stub: update the studio (tvhead-video bootstrap)`);
  let r; try { r = H.exportPackage({ id, target }); } catch (e) { die(e.message); }
  console.log(`package: ${r.dir}\nfiles:   ${r.files.join(', ')}${r.docs ? '' : '\n!! reference docs were not found on this machine: the package is incomplete (install the tvhead plugin)'}`);
  if (flag('--open')) { const o = target === 'codex' ? H.openInCodexDesktop(studio) : H.openFolder(r.dir); console.log(`open:    ${o.note} (${o.dir})`); }
  if (flag('--run')) {
    let app = null; try { app = JSON.parse(readFileSync(path.join(studio, '.app.json'), 'utf8')); process.kill(app.pid, 0); } catch { app = null; }
    const viaApp = app && await fetch(`${app.url}/api/handoff/run`, { method: 'POST', body: JSON.stringify({ jobId: id, target }), signal: AbortSignal.timeout(20000) }).then(x => x.json()).catch(() => null);
    if (viaApp?.error) die(`the app refused: ${viaApp.error}`);
    if (viaApp) console.log(target === 'codex' ? `run:     Codex CLI started by the app (${app.url}); log: ${path.join(studio, 'episodes', id, 'codex.log')}` : `run:     the job now waits for a Claude chat session (node app/bridge.mjs wait)`);
    else if (target !== 'codex') console.log('run:     the app is not running; start `claude` in the studio folder and paste the prompt below');
    else if (!H.HAS_CODEX_CLI) die('Codex CLI is not installed (npm i -g @openai/codex): open the package in Codex Desktop instead');
    else {
      const running = new Map();
      if (!H.startCodexCli(id, undefined, { running })) die('could not start Codex CLI (see the job error in the app)');
      console.log(`run:     codex exec is working in ${studio} (log: ${path.join(studio, 'episodes', id, 'codex.log')}) …`);
      while (running.has(id)) await new Promise(x => setTimeout(x, 1000));
      const job = JSON.parse(readFileSync(path.join(studio, 'episodes', id, 'job.json'), 'utf8'));
      console.log(`run:     finished, job status: ${job.status}${job.error ? ` (${job.error})` : ''}`);
    }
  }
  console.log(`\n── prompt (also in ${path.join(r.dir, 'prompt.txt')}) ──\n${r.prompt}`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await main('codex');
