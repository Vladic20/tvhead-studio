// Handoff: give an approved brief (with its plan and motion references) to the agent that executes it.
//   buildPrompt(target, { id, brief, feedback })   the task text for Claude Code (tvhead-video skill) or OpenAI Codex (self-contained)
//   exportPackage({ id, target })                  handoff/<id>-<target>/: brief.json, plan.md, instructions.md, prompt.txt, context.md, docs/ (+ AGENTS.md)
//   startCodexCli(id, feedback, { running })       `codex exec` in the studio folder, same lifecycle as the Claude CLI run in app/server.mjs
//   openInCodexDesktop(dir) / openFolder(dir)      best effort: `codex app <dir>` or the file manager
// Template texts live in lib/handoff-templates/ (the handoff skill's templates/ folder is a copy of them).
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync, mkdirSync, copyFileSync, createWriteStream, statSync, readdirSync, rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { STUDIO, getJob, setStatus, readJson } from '../app/jobs.mjs';
import { MOTION_STYLES, MEDIA_ROOT, isMotionLook, skillDir } from '../app/motion.mjs';

const WIN = process.platform === 'win32';
const TPL = path.join(path.dirname(fileURLToPath(import.meta.url)), 'handoff-templates');
const codexBin = () => process.env.TVHEAD_CODEX_BIN || 'codex';
const onPath = cmd => path.isAbsolute(cmd) ? existsSync(cmd) : !spawnSync(WIN ? 'where' : 'which', [cmd], { windowsHide: true }).status;
export const HAS_CODEX_CLI = onPath(codexBin());
export const TARGETS = ['claude', 'codex'];
export const DOCS = ['story-api.md', 'writing.md', 'direction.md', 'cast-and-world.md', 'motion.md'];

const q = s => /[\s&()^]/.test(s) ? `"${s}"` : s;   // shell: true on Windows hands the line to cmd.exe unquoted
const run = (bin, args, opts = {}) => spawn(WIN ? q(bin) : bin, WIN ? args.map(q) : args, { shell: WIN, windowsHide: true, ...opts });

let ver;   // `codex --version`, asked once
export function codexVersion() {
  if (ver !== undefined) return ver;
  if (!HAS_CODEX_CLI) return ver = null;
  const r = spawnSync(WIN ? q(codexBin()) : codexBin(), ['--version'], { shell: WIN, windowsHide: true, encoding: 'utf8', timeout: 15000 });
  return ver = r.status === 0 ? (String(r.stdout).trim().split(/\r?\n/).pop() || null) : null;
}

// ─── where things are ────────────────────────────────────────────────────────────────────────
// the tvhead-video reference docs: the studio's own copy, the installed skill, or the repo the template sits in
export function referencesDir(studio = STUDIO) {
  const sk = skillDir('tvhead-video');
  return [path.join(studio, 'docs', 'references'), sk && path.join(sk, 'references'), path.resolve(studio, '..', 'references')]
    .filter(Boolean).find(d => existsSync(path.join(d, 'story-api.md'))) || null;
}
const lookExample = (studio, look) => [`look-${look}`, look === 'cartoon' ? 'promo' : 'demo', 'demo'].map(e => path.join(studio, 'episodes', e, 'story.json')).find(f => existsSync(f)) || null;
const packageDir = (studio, id, target) => path.join(studio, 'handoff', `${id}-${target}`);
const checkArgs = (id, target) => {
  if (!/^[\w-]+$/.test(String(id || ''))) throw Object.assign(new Error('Bad job id'), { code: 'bad_id' });
  if (!TARGETS.includes(target)) throw Object.assign(new Error('target must be "claude" or "codex"'), { code: 'bad_target' });
};
const fill = (tpl, vars) => tpl.replace(/\{\{(\w+)\}\}/g, (_, k) => vars[k] ?? '').replace(/\n{3,}/g, '\n\n');
const template = name => readFileSync(path.join(TPL, name), 'utf8');
const slashed = v => Object.fromEntries(Object.entries(v).map(([k, x]) => [k, typeof x === 'string' && k !== 'feedbackNote' ? x.split(path.sep).join('/') : x]));   // one kind of slash in the instructions (the templates append /file)

// ─── the plan as text ────────────────────────────────────────────────────────────────────────
const pick = (o, ...keys) => { for (const k of keys) if (o && o[k] != null && o[k] !== '') return o[k]; return ''; };
function txt(v, lang) {
  if (v == null) return '';
  if (Array.isArray(v)) return v.map(x => txt(x, lang)).filter(Boolean).join('; ');
  if (typeof v === 'object') return v[lang] != null ? txt(v[lang]) : ['en', 'ru'].some(l => typeof v[l] === 'string') ? ['en', 'ru'].map(l => v[l]).filter(Boolean).join(' / ') : Object.entries(v).map(([k, x]) => `${k}: ${txt(x, lang)}`).join('; ');
  return String(v);
}
const cell = (v, n = 400) => txt(v).replace(/\s*\r?\n\s*/g, ' ').replace(/\|/g, '/').trim().slice(0, n) || ' ';
const bullets = v => (Array.isArray(v) ? v : [v]).map(x => txt(x)).filter(Boolean).map(x => `- ${x.replace(/\s*\r?\n\s*/g, ' ')}`).join('\n');
// the plan comes from lib/ideation.js buildBrief(): { angle: { title, pitch, arc, arc_note }, hook: { line, visual }, structure: [{ beat, summary, say_sample, visual_metaphor, seconds, pace }],
// rhythm: { note, total, target }, ending, endings[], visual_metaphors[], risk_notes[] }; older or hand-written plans with plain strings are read too
export function planScenes(plan) {
  const raw = pick(plan, 'structure', 'scenes', 'beats'), list = Array.isArray(raw) ? raw : Array.isArray(raw?.scenes) ? raw.scenes : [];
  return list.map((s, i) => typeof s === 'string' ? { n: i + 1, beat: s } : {
    n: i + 1, beat: pick(s, 'beat', 'title', 'name', 'stage', 'role'), summary: pick(s, 'summary', 'what', 'action'), seconds: pick(s, 'seconds', 'sec', 'duration', 'dur', 'time'), pace: pick(s, 'pace', 'tempo'),
    say: pick(s, 'say_sample', 'say', 'narration', 'line', 'text'), visual: pick(s, 'visual_metaphor', 'visual', 'metaphor', 'visualMetaphor', 'picture', 'image', 'shot'), motion: pick(s, 'motion', 'camera', 'transition', 'move') });
}
const REF_RULE = 'From a reference keep the order of elements, the rhythm and the camera moves. Text, colours, characters and data stay ours. Never copy footage, logos or wording from a reference, and do not download it.';
export function planMarkdown(brief = {}, id = '') {
  const p = brief.plan, refs = brief.references || [], out = [`# Plan: ${cell(brief.topic, 200)}`, '',
    `Job \`${id}\` · look \`${brief.look || 'doodle'}\` · ${brief.format || '16:9'} · ~${brief.duration || 60} s · narration: ${(brief.languages || ['en']).join(' + ')}${brief.pack?.title ? ` · style pack: ${cell(brief.pack.title, 120)}` : ''}`, ''];
  if (!p || typeof p !== 'object') out.push('This brief has no approved plan. Design the structure yourself from the topic and the notes (docs/writing.md: hook in the first line, one thread, an ending that pays off).', '');
  else {
    const sc = planScenes(p), a = p.angle, hk = p.hook, rh = p.rhythm, ending = txt(pick(p, 'ending', 'finale')), others = [].concat(p.endings || []).map(x => txt(x)).filter(x => x && x !== ending);
    const known = new Set(['version', 'idea', 'model', 'rounds', 'angle', 'hook', 'structure', 'scenes', 'beats', 'rhythm', 'ending', 'endings', 'finale', 'risks', 'riskNotes', 'risk', 'risk_notes', 'visual_metaphors']);
    out.push('The user approved this plan. Follow it scene by scene: same order, same beats, same visual metaphors. A plan scene is a block: it may become one to three story scenes. Do not re-invent the structure.', '');
    const angle = a && typeof a === 'object' ? [a.title && `**${cell(a.title, 200)}**`, txt(a.pitch), (a.arc || a.arc_note) && `Arc: ${[a.arc, a.arc_note].filter(Boolean).join('. ')}`].filter(Boolean).join('\n\n') : txt(a);
    const hook = hk && typeof hk === 'object' && (hk.line != null || hk.visual != null) ? [hk.line && `Say (first 3-5 s): "${txt(hk.line)}"`, hk.visual && `On screen: ${txt(hk.visual)}`].filter(Boolean).join('\n\n') : txt(hk);
    const rhythm = rh && typeof rh === 'object' && rh.note != null ? `${rh.note}${rh.total ? ` (plan ${rh.total} s, target ${rh.target ?? brief.duration} s)` : ''}` : txt(rh);
    for (const [title, v] of [['Angle', angle], ['Hook', hook], ['Rhythm', rhythm]]) if (v) out.push(`## ${title}`, '', v, '');
    if (sc.length) {
      const col = (k, n) => sc.some(s => txt(s[k])) ? [k, n] : null, extra = [col('summary', 300), col('motion', 200)].filter(Boolean);
      const head = ['#', 'beat', ...(extra[0]?.[0] === 'summary' ? ['what happens'] : []), 'seconds', 'pace', 'say (sample)', 'visual metaphor', ...(extra.some(e => e[0] === 'motion') ? ['motion'] : [])];
      const rowOf = s => [s.n, cell(s.beat, 160), ...(extra[0]?.[0] === 'summary' ? [cell(s.summary, 300)] : []), cell(s.seconds, 20), cell(s.pace, 80), cell(s.say, 320), cell(s.visual, 400), ...(extra.some(e => e[0] === 'motion') ? [cell(s.motion, 200)] : [])];
      out.push('## Scenes', '', `| ${head.join(' | ')} |`, `|${head.map(() => '---').join('|')}|`, ...sc.map(s => `| ${rowOf(s).join(' | ')} |`), '',
        'Seconds are targets, not something you write into story.json: a scene lasts as long as its narration (about 2.5 words per second). The "say" column is a sample of the tone: write the final lines natively in each language.', '');
    }
    if (ending) out.push('## Ending', '', `The last line the user chose: "${ending}"`, '');
    if (others.length) out.push(`## ${ending ? 'Other endings considered (not chosen)' : 'Endings'}`, '', bullets(others), '');
    const risks = pick(p, 'risk_notes', 'risks', 'riskNotes', 'risk');
    if (txt(risks)) out.push('## Risks (check before writing)', '', bullets(risks), '');
    if (txt(p.visual_metaphors)) out.push('## Spare picture ideas', '', bullets(p.visual_metaphors), '');
    for (const [k, v] of Object.entries(p)) if (!known.has(k) && txt(v)) out.push(`## ${k}`, '', typeof v === 'object' ? bullets(v) : txt(v), '');
  }
  if (refs.length) out.push('## Motion references', '', REF_RULE, '', ...refs.map((r, i) => `${i + 1}. **${cell(r.title || r.id || 'reference', 200)}**${r.author ? ` (${cell(r.author, 80)})` : ''}${r.url ? `: ${r.url}` : ''}${r.keep ? `\n   - keep: ${cell(r.keep, 1000)}` : ''}${r.prompt ? `\n   - how it moves: ${cell(r.prompt, 1500)}` : ''}`), '');
  if (brief.notes) out.push('## Notes from the user', '', String(brief.notes).trim(), '');
  return out.join('\n');
}

// ─── prompts ─────────────────────────────────────────────────────────────────────────────────
function vars({ id, brief = {}, feedback, studio = STUDIO, target }) {
  const langs = brief.languages?.length ? brief.languages : ['en'], dir = path.join(studio, 'episodes', id), pkg = packageDir(studio, id, target);
  const docs = existsSync(path.join(pkg, 'docs', 'story-api.md')) ? path.join(pkg, 'docs') : referencesDir(studio), vertical = brief.format === '9:16';
  const copy = [`"look": "${brief.look || 'doodle'}"`, `"format": "${brief.format || '16:9'}"`, `"languages": ${JSON.stringify(langs)}`];
  if (brief.arc && brief.arc !== 'auto') copy.push(`"arc": "${brief.arc}"`);
  if (brief.music === 'none') copy.push('"music": false'); else if (brief.music && brief.music !== 'auto') copy.push(`"music": "${brief.music}"`);
  if (brief.captions) copy.push('"captions": true');
  const voice = Object.fromEntries(langs.filter(l => brief.voices?.[l]).map(l => [l, brief.voices[l]]));
  if (Object.keys(voice).length) copy.push(`"voice": ${JSON.stringify(voice)}`);
  const ms = skillDir('motion-studio'), st = MOTION_STYLES[brief.look];
  return { id, studio, jobDir: dir, package: pkg, docs: docs || 'docs', hasDocs: !!docs,
    docsNote: docs ? '' : ' (NOT FOUND on this machine: install the tvhead plugin or run the tvhead-video bootstrap, then export again)',
    topic: String(brief.topic || '').replace(/\s+/g, ' ').slice(0, 300), languages: langs.join(', '), firstLang: langs[0], format: brief.format || '16:9', size: vertical ? '1080×1920' : '1920×1080',
    duration: brief.duration || 60, words: Math.round((brief.duration || 60) * 2.5), look: brief.look || 'doodle', example: lookExample(studio, brief.look) || '(no example story for this look)',
    copyFields: copy.join(', '), sayShape: `{ ${langs.map(l => `"${l}": "..."`).join(', ')} }`,
    themeNote: brief.theme === 'reference' ? 'The brief asks for a palette taken from the reference images: derive `"theme": { "preset": …, "paper": …, "ink": …, "accent": … }` from the images in refs/ (motion.md §5).' : (brief.look || 'doodle') === 'doodle' && brief.theme ? `Set \`"theme": "${brief.theme}"\`.` : 'Leave `theme` out: the look brings its own palette.',
    planNote: brief.plan ? `The brief has an approved \`plan\` (readable version: ${path.join(pkg, 'plan.md')}). Follow it scene by scene: one or more story scenes per plan scene, same order, same visual metaphors, the same hook and ending. Do not re-invent the structure. If a metaphor cannot be drawn with the names in story-api.md, pick the closest drawable one and say so in that scene's \`note\`.` : 'The brief has no plan: choose the angle and the structure yourself (writing.md).',
    referencesNote: brief.references?.length ? `The brief has ${brief.references.length} motion reference(s) in \`references\` (title, url, prompt = how it moves, keep = what the user wants from it). ${REF_RULE} Translate them into this engine's transitions, \`cam\` moves and timing cues.` : 'The brief has no motion references.',
    feedbackNote: feedback ? `This is a revision. The user reviewed the storyboard and wrote: "${String(feedback).replace(/\s+/g, ' ').slice(0, 2000)}". Do not start over: edit ${path.join(dir, 'story.json')} to apply exactly this, keep everything else, then run the storyboard step again.` : '',
    autoRender: brief.autoRender ? 'This brief has `autoRender`: the storyboard command itself starts the final render after the stills. That is the user\'s choice; you still never start a render yourself. ' : '',
    doneStatus: brief.autoRender ? '`storyboard` (or `rendering`: this brief has autoRender)' : '`storyboard`',
    motionStyle: st?.style || '', motionLabel: st?.label || '', motionSkills: (st?.skills || []).join(', '), motionSkill: ms || '', motionProject: path.join(MEDIA_ROOT, id),
    motionExtra: (st?.skills || []).filter(x => x !== 'motion-studio').map(x => skillDir(x)).filter(Boolean).map(d => path.join(d, 'SKILL.md')).join(', ') };
}

// same text the app's headless Claude run uses (app/server.mjs startClaudeCli / startClaudeMotion)
function claudePrompt(v, brief, feedback) {
  const { id, studio } = v;
  if (isMotionLook(brief.look)) {
    const st = MOTION_STYLES[brief.look], ms = v.motionSkill || '<motion-studio skill folder>', proj = v.motionProject;
    const steps = feedback
      ? `The user sent storyboard feedback: "${feedback}". The project already exists in ${proj}: apply the feedback there (script, scenes, re-voice changed lines), then continue from step 4.`
      : `1. node app/bridge.mjs claim ${id}
2. bash "${ms}/scripts/new-project.sh" "${proj}" ${st.style}
3. In ${proj}: write tools/script.mjs for this topic (keep the style's scene ids and structure; hook in the first line; CTA at the end; numbers only from code or real data), npm run voice, npm run asr (fix pronunciation in say and re-voice if needed), npm run music, adapt the scene components so every on-screen text matches the new script (keep text in the safe zone).`;
    return `You are processing a job from the tvhead studio app (${studio}). Use the skill(s) ${st.skills.join(', ')}: read ${ms}/SKILL.md${v.motionExtra ? ' and ' + v.motionExtra.split(', ').join(' and ') : ''}. Work without asking questions.
Job id: ${id}. Brief: ${path.join(v.jobDir, 'brief.json')}: topic, languages (narrate in the first one), duration in seconds, notes, castIdeas, worldIdeas, libraryItems (their images are in ${path.join(v.jobDir, 'refs')}: Read every image). Style: "${st.style}": ${st.label}.
${brief.plan ? 'The brief has an approved "plan" (angle, hook, scene structure with visual metaphors, rhythm, ending): the script follows it scene by scene inside the style\'s scene structure. ' : ''}${brief.references?.length ? `The brief has "references" (motion references). ${REF_RULE}` : ''}
${steps}
4. npx tsc --noEmit -p . ; npm run stills -- <one frame per scene>; Read out/stills/sheet.jpg and fix obvious problems once.
5. Write ${path.join(v.jobDir, 'motion.json')} as {"title": "...", "scenes": [{"id": "<scene id>", "note": "one line: what is on screen"}]} (keep other keys if the file exists), then run: node app/bridge.mjs motion-ready ${id} "${proj}"
Do not run npm run render or deliver: the app does that after the user approves.`;
  }
  return `Use the tvhead-video skill. You are processing a job from the tvhead studio app in ${studio}.
Job id: ${id}. ${feedback ? `The user sent storyboard feedback: "${feedback}". Revise episodes/${id}/story.json accordingly.` : `Read episodes/${id}/brief.json (and any images in episodes/${id}/refs/) and write episodes/${id}/story.json.`}
${brief.plan ? `The brief has an approved "plan" (angle, hook, scene structure with visual metaphors, rhythm, ending, risk notes${existsSync(path.join(v.package, 'plan.md')) ? `; readable version: ${path.join(v.package, 'plan.md')}` : ''}): follow the plan scene by scene, do not re-invent the structure. ` : ''}${brief.references?.length ? `The brief has "references" (motion references: title, url, prompt, keep). ${REF_RULE} ` : ''}Follow SKILL.md section "App jobs": claim with \`node app/bridge.mjs claim ${id}\`, design the cast and world (story "characters" + scene "set", see references/cast-and-world.md; use the brief's castIdeas / worldIdeas / libraryItems images, invent the rest by meaning), write the story (every scene gets a "note"; say as {"en","ru"} for each language in the brief; copy the brief's "format", "look" and "arc" (unless "auto") into story.json, and "music" unless it is "auto" ("none" → "music": false)), then run \`node app/bridge.mjs storyboard ${id}\` and look at the sheet it prints; fix obvious problems once. Do not render the final video: the app does that after the user approves.`;
}

// Codex has no Claude skills: everything it needs is in the prompt, AGENTS.md and the copied docs
function codexPrompt(v, brief, feedback) {
  const { id, studio } = v, d = f => path.join(v.docs, f);
  const head = `You are the executing agent for one job of "tvhead studio": a local Node app that turns a topic into a narrated motion video (one story.json per episode, frames drawn by code in headless Chrome, voice and music added at render time). The studio folder is ${studio}: work there (cd into it first) and read ${path.join(studio, 'AGENTS.md')} before anything else. Work without asking questions.
Job id: ${id}. Topic: "${v.topic}". Look: ${v.look}, format ${v.format} (${v.size}), about ${v.duration} s, narration: ${v.languages}.`;
  if (isMotionLook(brief.look)) {
    if (!v.motionSkill) return `${head}
This job uses a motion look ("${v.look}": ${v.motionLabel}). Motion looks are not part of the studio engine: they are built with the "motion-studio" skill (a Claude Code skill with its own Remotion project template), and that skill is not installed on this machine, so this job cannot be executed here. Do not improvise a different pipeline. Run: node app/bridge.mjs fail ${id} "motion looks need the motion-studio skill: install the tvhead plugin and run this job with Claude Code, or choose a tvhead look" and stop.`;
    return `${head}
This job uses a motion look ("${v.look}": ${v.motionLabel}). Motion looks are not part of the studio engine: they are built with the "motion-studio" skill, which is written for Claude Code. You have no skill loader, so read its instructions as a plain document and follow them: ${path.join(v.motionSkill, 'SKILL.md')}${v.motionExtra ? ` (also ${v.motionExtra})` : ''}. The project folder is ${v.motionProject} (outside the studio: you need write access there and network access for npm and the voice API). If you cannot write there or a step of the skill is unavailable to you, run \`node app/bridge.mjs fail ${id} "<what is missing>"\` and stop: do not fake a result.
Brief: ${path.join(v.jobDir, 'brief.json')} (topic, languages: narrate in the first one, duration, notes, castIdeas, worldIdeas, libraryItems; look at every image in ${path.join(v.jobDir, 'refs')}). ${v.planNote} ${v.referencesNote}
Steps:
${feedback ? `The user sent storyboard feedback: "${feedback}". The project already exists in ${v.motionProject}: apply the feedback there (script, scenes, re-voice changed lines), then continue from step 4.` : `1. node app/bridge.mjs claim ${id}
2. bash "${path.join(v.motionSkill, 'scripts', 'new-project.sh')}" "${v.motionProject}" ${v.motionStyle}
3. In ${v.motionProject}: write tools/script.mjs for this topic (keep the style's scene ids and structure; hook in the first line; CTA at the end; numbers only from the brief or real data), npm run voice, npm run asr, npm run music, adapt the scene components so every on-screen text matches the new script.`}
4. npx tsc --noEmit -p . ; npm run stills -- <one frame per scene>; look at out/stills/sheet.jpg and fix obvious problems once.
5. Write ${path.join(v.jobDir, 'motion.json')} as {"title": "...", "scenes": [{"id": "<scene id>", "note": "one line: what is on screen"}]}, then from ${studio} run: node app/bridge.mjs motion-ready ${id} "${v.motionProject}"
Never run npm run render or deliver: the app renders after the user approves the storyboard.`;
  }
  return `${head}
${feedback ? v.feedbackNote + '\n' : ''}Reference docs${v.docsNote} (plain markdown; they are the only API, read them): ${d('story-api.md')} (the whole story.json API: read it completely), ${d('writing.md')}, ${d('cast-and-world.md')}, ${d('motion.md')}, ${d('direction.md')}. Example story in this look: ${v.example}.${existsSync(path.join(v.package, 'instructions.md')) ? ` The full task sheet is ${path.join(v.package, 'instructions.md')}.` : ''}
Steps:
1. node app/bridge.mjs show ${id}   (the job, the brief, feedback, absolute paths of the reference images)
2. node app/bridge.mjs claim ${id}   (the app shows that the storyboard is being written)
3. Read ${path.join(v.jobDir, 'brief.json')} and look at every image in ${path.join(v.jobDir, 'refs')} (also refs/library). ${v.planNote}
4. ${feedback ? 'Edit' : 'Write'} ${path.join(v.jobDir, 'story.json')}. Rules that matter:
   - top level: "title" as {"en","ru"}, then ${v.copyFields} (copied from the brief). ${v.themeNote}
   - 2-4 named "characters" and 2-4 scene "set"s that come from the topic and from the brief's castIdeas / worldIdeas / libraryItems (cast-and-world.md), not the bare default figure on an empty page;
   - every scene has "say" as ${v.sayShape} (written natively in each language, not translated word for word; 6-22 words; about ${v.words} words in total per language for ${v.duration} s) and "note" as {"en","ru"} (one line: what is on screen);
   - never write durations: a scene lasts as long as its narration. Things appear on a spoken word ("on") or at a fraction ("at"); cues in a multilingual story need "at" or a word per language;
   - use only the faces, poses, props, layouts, sets, transitions and camera names listed in story-api.md: an unknown name fails the build;
   - no invented numbers or facts: charts and counters only with numbers from the brief or the plan; write "dollars", not "$", inside "say";
   - coordinates are the 1280×720 world even for 9:16 (they are mapped; see "Vertical 9:16" in story-api.md).
   ${v.referencesNote}
5. node app/bridge.mjs storyboard ${id}   (validates story.json, draws one still per scene and hands the storyboard to the user in the app; no paid API calls). If it prints an error or warnings, fix story.json and run it again.
6. Look at the contact sheet ${path.join(v.jobDir, 'build', v.firstLang, 'sheet.png')} (and build/cast/sheet.png, and the "Checks" list in build/proposal.md). Fix overlaps, things off-frame, empty or cluttered frames and anything that departs from the plan, once, then run step 5 again.
Do NOT render the final video (no \`node make.mjs ${id}\` without --stills, no \`bridge.mjs render\`): the app renders after the user approves the storyboard. ${v.autoRender}Do not touch .env, engine/, lib/, app/ or other episodes. If you cannot finish, run \`node app/bridge.mjs fail ${id} "<reason>"\` instead of leaving the job hanging.
Done when \`node app/bridge.mjs show ${id}\` reports status ${v.doneStatus.replace(/`/g, '"')} and the sheet matches the plan. Finish with three lines: scenes written, what you changed after looking at the sheet, anything the user should check.`;
}

export function buildPrompt(target, { id, brief, feedback, studio = STUDIO } = {}) {
  checkArgs(id, target);
  brief ||= readJson(path.join(studio, 'episodes', id, 'brief.json')) || {};
  const v = vars({ id, brief, feedback, studio, target });
  return target === 'codex' ? codexPrompt(v, brief, feedback) : claudePrompt(v, brief, feedback);
}

// ─── package ─────────────────────────────────────────────────────────────────────────────────
// Codex reads AGENTS.md from its working folder: make sure the studio has the current one
export function ensureAgentsFile(studio = STUDIO) {
  const src = path.join(TPL, 'AGENTS.md'), dst = path.join(studio, 'AGENTS.md');
  try { if (!existsSync(dst) || readFileSync(dst, 'utf8') !== readFileSync(src, 'utf8')) copyFileSync(src, dst); } catch {}
  return dst;
}
function contextMarkdown(v, brief, copied) {
  const refs = brief.references || [], dir = v.jobDir, imgs = [];
  const walk = (d, depth) => { try { for (const e of readdirSync(d, { withFileTypes: true })) e.isDirectory() ? depth < 2 && walk(path.join(d, e.name), depth + 1) : /\.(png|jpe?g|webp|gif)$/i.test(e.name) && imgs.push(path.join(d, e.name)); } catch {} };
  walk(path.join(dir, 'refs'), 0);
  const doc = (f, what) => `- \`${path.join(v.package, 'docs', f)}\`: ${what}${copied.includes(f) ? '' : ' (NOT FOUND on this machine: install the tvhead plugin, then export again)'}`;
  return [`# Context for job \`${v.id}\``, '', 'Absolute paths on this machine. Everything under `docs/` is a copy made at export time, so this folder works without the Claude skill.', '',
    '## Folders', '', `- studio (work here): \`${v.studio}\``, `- the job: \`${dir}\` (\`brief.json\`, \`job.json\`, \`refs/\`, later \`story.json\` and \`build/\`)`, `- this package: \`${v.package}\``, `- guide for agents: \`${path.join(v.studio, 'AGENTS.md')}\``, '',
    '## Docs', '', doc('story-api.md', 'the whole story.json API: looks, scenes, cast, props, cues, transitions, vertical 9:16. Read it completely; unknown names fail the build'),
    doc('writing.md', 'how the narration sounds, arcs (heartbeat, payoff), density'), doc('direction.md', 'quality rules, plan cards, acceptance'),
    doc('cast-and-world.md', 'designing characters and sets from the topic, the parts and sets catalogs'), doc('motion.md', 'seams, staging, kinetic type, infographics, using references (§5)'), '',
    '## Examples', '', `- story in the look \`${v.look}\`: \`${v.example}\``, `- bilingual doodle story: \`${path.join(v.studio, 'episodes', 'demo', 'story.json')}\``, `- every other look: \`${path.join(v.studio, 'episodes', 'look-<name>', 'story.json')}\``, '',
    '## Reference images of this job', '', imgs.length ? imgs.map(f => `- \`${f}\``).join('\n') : '- none', '',
    '## Motion references', '', refs.length ? REF_RULE : 'None in this brief.', '',
    ...refs.map((r, i) => `${i + 1}. ${cell(r.title || r.id || 'reference', 200)}${r.author ? ` (${cell(r.author, 80)})` : ''}${r.url ? `: ${r.url}` : ''}${r.tags?.length ? `\n   - tags: ${r.tags.map(x => cell(x, 40)).join(', ')}` : ''}${r.keep ? `\n   - keep: ${cell(r.keep, 1000)}` : ''}`), '',
    ...(isMotionLook(brief.look) ? ['## Motion look', '', `- style: \`${v.motionStyle}\` (${v.motionLabel})`, `- motion-studio skill: ${v.motionSkill ? `\`${v.motionSkill}\`` : 'NOT INSTALLED: this job needs it'}`, `- project folder: \`${v.motionProject}\``, ''] : []),
    '## Commands (from the studio folder)', '', '```', `node app/bridge.mjs show ${v.id}`, `node app/bridge.mjs claim ${v.id}`, `node app/bridge.mjs storyboard ${v.id}`, `node make.mjs ${v.id} --stills auto --lang ${v.firstLang}   # stills only, no status change`, `node app/bridge.mjs fail ${v.id} "reason"`, '```', ''].join('\n');
}

export function exportPackage({ id, target, studio = STUDIO, feedback } = {}) {
  checkArgs(id, target);
  const briefFile = path.join(studio, 'episodes', id, 'brief.json'), brief = readJson(briefFile);
  if (!brief) throw Object.assign(new Error(`No brief for job "${id}"`), { code: 'job_not_found' });
  const dir = packageDir(studio, id, target), write = (name, text) => writeFileSync(path.join(dir, name), text.endsWith('\n') ? text : text + '\n');
  rmSync(dir, { recursive: true, force: true }); mkdirSync(path.join(dir, 'docs'), { recursive: true });
  const src = referencesDir(studio), copied = [];
  if (src) for (const f of DOCS) if (existsSync(path.join(src, f))) { copyFileSync(path.join(src, f), path.join(dir, 'docs', f)); copied.push(f); }
  ensureAgentsFile(studio);
  const v = vars({ id, brief, feedback, studio, target });
  copyFileSync(briefFile, path.join(dir, 'brief.json'));
  write('plan.md', planMarkdown(brief, id));
  write('context.md', contextMarkdown(v, brief, copied));
  write('instructions.md', fill(template(isMotionLook(brief.look) ? 'instructions-motion.md' : `instructions-${target}.md`), { ...slashed(v), agent: target === 'codex' ? 'Codex' : 'Claude Code',
    motionSkillNote: v.motionSkill ? `The skill is installed here: \`${v.motionSkill}\`. ${target === 'codex' ? 'Codex has no skill loader: read its `SKILL.md` as a plain document and follow it.' : 'Use it as a skill.'}` : 'The motion-studio skill is NOT installed on this machine, so this job cannot be executed here: report it with the `fail` command below and stop.' }));
  if (target === 'codex') copyFileSync(path.join(TPL, 'AGENTS.md'), path.join(dir, 'AGENTS.md'));
  const prompt = buildPrompt(target, { id, brief, feedback, studio });   // after the files exist: the prompt points at them
  write('prompt.txt', prompt);
  const files = ['brief.json', 'plan.md', 'instructions.md', 'prompt.txt', 'context.md', ...(target === 'codex' ? ['AGENTS.md'] : []), ...copied.map(f => `docs/${f}`)];
  return { dir, files, prompt, studio, docs: copied.length === DOCS.length };
}

// ─── Codex CLI ───────────────────────────────────────────────────────────────────────────────
// codex-cli 0.166: `codex exec [OPTIONS] [PROMPT]`; the prompt is read from stdin when it is `-`; exec never stops to ask for approval.
// workspace-write lets it write inside the working folder and run node; network is switched on for headless Chrome and the app API.
export function codexArgs(brief = {}) {
  const args = ['exec', '--skip-git-repo-check', '--sandbox', process.env.TVHEAD_CODEX_SANDBOX || 'workspace-write', '-c', 'sandbox_workspace_write.network_access=true', '--color', 'never'];
  if (process.env.TVHEAD_CODEX_MODEL) args.push('--model', process.env.TVHEAD_CODEX_MODEL);
  if (isMotionLook(brief.look)) { mkdirSync(MEDIA_ROOT, { recursive: true }); args.push('--add-dir', MEDIA_ROOT); }
  return [...args, '-'];
}
const MSG = {
  ru: { start: 'Codex CLI пишет раскадровку', revise: 'Codex CLI вносит правки', board: 'Codex написал историю, рисую кадры', fail: 'Codex CLI завершился без раскадровки', nocli: 'Codex CLI не найден',
    login: 'Codex CLI не вошёл в аккаунт. Выполни в терминале `codex login`, потом нажми «Повторить» и запусти Codex ещё раз. Бриф сохранён: его можно экспортировать и отдать Claude Code или Codex Desktop.',
    quota: 'У Codex закончился лимит или оплата. Подожди или проверь тариф, потом нажми «Повторить». Бриф сохранён: его можно экспортировать.',
    exit: (id, c, tail) => `Codex CLI вышел с кодом ${c} и не сдал раскадровку. Подробности в episodes/${id}/codex.log${tail ? `: ${tail}` : ''}. Бриф сохранён: нажми «Повторить» или экспортируй его.`,
    install: 'Codex CLI не установлен (npm i -g @openai/codex) или не виден в PATH. Бриф сохранён: его можно экспортировать для Codex Desktop или Claude Code.',
    motion: 'Motion-стили собираются скиллом motion-studio (Claude Code), а он не установлен. Установи плагин tvhead или выбери обычный стиль.' },
  en: { start: 'Codex CLI is writing the storyboard', revise: 'Codex CLI is applying the notes', board: 'Codex wrote the story, drawing the stills', fail: 'Codex CLI stopped without a storyboard', nocli: 'Codex CLI not found',
    login: 'Codex CLI is not logged in. Run `codex login` in a terminal, then press Retry and start Codex again. The brief is kept: you can also export it for Claude Code or Codex Desktop.',
    quota: 'Codex ran out of quota or billing. Wait or check your plan, then press Retry. The brief is kept: you can export it.',
    exit: (id, c, tail) => `Codex CLI exited with code ${c} and did not hand in a storyboard. See episodes/${id}/codex.log${tail ? `: ${tail}` : ''}. The brief is kept: press Retry or export it.`,
    install: 'Codex CLI is not installed (npm i -g @openai/codex) or not on PATH. The brief is kept: you can export it for Codex Desktop or Claude Code.',
    motion: 'Motion looks are built with the motion-studio skill (Claude Code), which is not installed. Install the tvhead plugin or pick a regular look.' },
};

export function startCodexCli(id, feedback, { running, bin, studio = STUDIO, storyboard } = {}) {
  const job = getJob(id), brief = readJson(path.join(studio, 'episodes', id, 'brief.json')) || job?.brief || {};
  if (!job || !running || running.has(id)) return false;
  const m = MSG[brief.uiLang === 'ru' ? 'ru' : 'en'], cmd = bin || codexBin(), dir = path.join(studio, 'episodes', id);
  if (bin ? !onPath(bin) : !HAS_CODEX_CLI) { setStatus(id, 'error', m.nocli, { error: m.install }); return false; }
  if (isMotionLook(brief.look) && !skillDir('motion-studio')) { setStatus(id, 'error', m.fail, { error: m.motion }); return false; }
  let prompt;
  try { prompt = exportPackage({ id, target: 'codex', studio, feedback }).prompt; } catch (e) { setStatus(id, 'error', m.fail, { error: e.message }); return false; }
  const logFile = path.join(dir, 'codex.log'), log = createWriteStream(logFile, { flags: 'a' }), t0 = Date.now(), args = codexArgs(brief);
  log.write(`\n── ${new Date().toISOString()} ${cmd} ${args.join(' ')}${feedback ? ' (revision)' : ''}\n`);
  const p = run(cmd, args, { cwd: studio, env: { ...process.env } });
  running.set(id, p);
  p.stdin.on('error', () => {}); p.stdin.end(prompt);
  p.stdout.pipe(log, { end: false }); p.stderr.pipe(log, { end: false });
  setStatus(id, 'storyboarding', feedback ? m.revise : m.start, { error: null, notice: null });
  let over = false;
  const finish = code => {
    if (over) return; over = true;
    if (running.get(id) === p) running.delete(id);
    log.end();
    const j = getJob(id); if (!j) return;
    const story = path.join(dir, 'story.json'), fresh = existsSync(story) && statSync(story).mtimeMs >= t0 - 1000;
    const failed = () => { const k = getJob(id); if (k && k.status === 'storyboarding') setStatus(id, 'error', m.fail, { error: m.exit(id, code, '') }); };
    // the agent wrote the story but could not draw the stills (a sandbox without Chrome): the app draws them itself
    if (fresh && brief.family !== 'motion' && (j.status === 'storyboarding' || (j.status === 'error' && j.error !== 'cancelled'))) {
      setStatus(id, 'storyboarding', m.board, { error: null });
      return (storyboard || appStoryboard)(id, { running, studio, onExit: failed });
    }
    if (j.status !== 'storyboarding') return;
    let tail = ''; try { tail = readFileSync(logFile, 'utf8').slice(-4000); } catch {}
    const last = tail.split(/\r?\n/).map(s => s.trim()).filter(s => s && !s.startsWith('──')).pop() || '';
    const error = code === 'ENOENT' ? m.install
      : /not logged in|codex login|401 unauthorized|unauthorized|invalid api key|incorrect api key|authentication|no auth/i.test(tail) ? m.login
      : /usage limit|rate limit|quota|insufficient_quota|billing/i.test(tail) ? m.quota
      : m.exit(id, code, last.slice(0, 300));
    setStatus(id, 'error', m.fail, { error });
  };
  p.on('error', e => finish(e.code || 'spawn'));
  p.on('close', code => finish(code));
  return true;
}
// the bridge sets storyboard / error itself; onExit only catches a silent exit
function appStoryboard(id, { running, studio, onExit }) {
  const p = spawn(process.execPath, [path.join(studio, 'app', 'bridge.mjs'), 'storyboard', id], { cwd: studio, stdio: 'ignore', windowsHide: true });
  running.set(id, p);
  const end = () => { if (running.get(id) === p) running.delete(id); onExit(); };
  p.on('error', end); p.on('exit', end);
}

// ─── open ────────────────────────────────────────────────────────────────────────────────────
const detach = (cmd, args, opts = {}) => { try { const p = spawn(cmd, args, { stdio: 'ignore', detached: true, windowsHide: true, ...opts }); p.on('error', () => {}); p.unref(); return true; } catch { return false; } };
export function openFolder(dir) {
  if (!dir || !existsSync(dir)) return { opened: null, dir, note: 'folder not found' };
  const ok = WIN ? detach('explorer.exe', [dir], { windowsHide: false }) : detach(process.platform === 'darwin' ? 'open' : 'xdg-open', [dir]);
  return { opened: ok ? 'folder' : null, dir, note: ok ? 'opened in the file manager' : 'could not start the file manager' };
}
let hasApp;   // does this Codex CLI have the `app` subcommand (Desktop launcher)?
export function openInCodexDesktop(dir) {
  if (!dir || !existsSync(dir)) return { opened: null, dir, note: 'folder not found' };
  if (HAS_CODEX_CLI) {
    hasApp ??= spawnSync(WIN ? q(codexBin()) : codexBin(), ['app', '--help'], { shell: WIN, windowsHide: true, timeout: 15000 }).status === 0;
    if (hasApp && detach(WIN ? q(codexBin()) : codexBin(), ['app', WIN ? q(dir) : dir], { shell: WIN })) return { opened: 'codex-app', dir, note: 'asked Codex Desktop to open the folder (codex app <dir>; it offers the installer when the app is missing)' };
  }
  return { ...openFolder(dir), fallback: true };
}
