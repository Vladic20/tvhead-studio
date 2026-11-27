---
name: ideation
description: Plans a video idea BEFORE anyone writes a story.json or a script, using only free OpenRouter models - a raw idea becomes 3 genuinely different angles (hook for the first 3-5 seconds, a real arc, a visual metaphor per thesis, a rhythm plan, ending options, risk notes), the user picks and refines one, and a final brief is handed to the tvhead-video or handoff skill. Use when the user says "plan a video", "give me angles / hooks / variants for this idea", "what is the best way to tell this", "спланируй ролик", "придумай подходы / хук / концовку", or opens the Plan tab of tvhead studio; also before any tvhead-video job whose idea is still vague. Costs no Claude tokens for the thinking and no money
---

# ideation

Raw idea in, an approved plan out. The thinking is done by **free** OpenRouter models (`openrouter/free` and ids ending in `:free`, a fallback chain, a disk cache), not by you: your job is to run the steps, show the user the choices and pass the result on. No story.json is written here.

`${CLAUDE_SKILL_DIR}` = this skill's folder. The studio = `$TVHEAD_STUDIO` or `~/tvhead-studio` (created by the tvhead-video skill: `bash "<tvhead-video skill>/scripts/bootstrap.sh"`). The code lives in the studio (`lib/ideation.js`); the script here only drives it, so the app's **Plan** tab and this CLI share the same plans (`<studio>/plans/<id>/plan.json`).

## Flow

idea → angles → the user picks (and edits) → refine rounds → brief → handoff.

```bash
ID="${CLAUDE_SKILL_DIR}/scripts/ideate.mjs"
node "$ID" ideate "почему мы устаём, даже когда высыпаемся" --format 9:16 --duration 60 --lang ru --look auto
#   → { planId, angles: [3], recommended: { id, why }, hook_options, visual_metaphors, risk_notes, model, attempts }
node "$ID" more <planId>                                       # other variants (the earlier rounds stay in the plan)
node "$ID" refine <planId> --angle a2 --notes "хук жёстче, без морали в конце"   # repeatable; → { angle, changes, risk_notes }
node "$ID" brief <planId> --angle a2                           # → { planId, brief }: the body for POST /api/jobs
node "$ID" list | show <planId> | models | prompts
```

Flags: `--lang ru|en|ru,en` (narration; drafts are written in the first one), `--ui ru|en` (the language of titles and notes, defaults to the narration language), `--look auto|<look id>`, `--notes "..."`, `--fresh` (skip the cache), `--studio <dir>`. Progress ("asking <model>…") goes to stderr, the JSON to stdout. Exit code 2 = no `OPENROUTER_API_KEY` in the studio `.env` (the key is free: openrouter.ai/keys); then plan by hand with the same schema, or ask the user for the key.

1. **Ideate.** Show the user the angles compactly: title, pitch, the hook line and its first-second picture, the scores, the recommended one and why, then the risk notes. Do not pick silently unless they asked for a fully automatic run (then take `recommended`).
2. **Refine** the chosen angle with the user's words as `--notes`. Each pass applies the notes, tightens the hook, re-runs the boring-scene check and fixes the timing; `changes` says what moved. Repeat until the user is happy; two passes are usually enough.
3. **Brief.** `brief` is deterministic (no model call): it folds the angle into `{ topic, languages, format, duration, look, arc, notes, plan, references, pack }`. `notes` is a readable summary for the storyboard author, `plan` is the whole structure.
4. **Handoff.** With the app running, `POST http://localhost:4777/api/jobs` with the brief plus `engine` (`cli` | `session` | `codex`) and `planId`, then `POST /api/plans/<planId>/sent { jobId }`. From there the **tvhead-video** skill writes the story.json (it must keep the angle, the hook, the scene order and the rhythm, and polish the wording; one plan scene is a block that may become 2-3 story scenes), and the **handoff** skill packs the job for Claude Code or Codex Desktop. Verify every `risk_notes` line that starts with "verify" before the fact goes into narration.

## What a plan contains

```
{ angles: [ { id, title, pitch,
              hook: { line /* said in the first 3-5 s */, visual /* what moves in the first second */ },
              arc: 'heartbeat' | 'payoff' | 'custom', arc_note,
              structure: [ { beat: 'hook'|'setup'|'turn'|'escalation'|'proof'|'payoff'|'cta', summary, say_sample, visual_metaphor, seconds, pace: 'fast'|'steady'|'pause' } ],
              endings: [2-3], look_suggestion: { id, why }, score: { hook, clarity, visual, novelty } /* 1-5 */ } ],
  recommended: { id, why }, visual_metaphors: [...], hook_options: [...], risk_notes: [...] }
```

The plan file: `{ id, createdAt, updatedAt, input, rounds: [{ kind: 'ideate'|'refine', at, model, result }], chosen, angle, brief, jobId, status: 'ideating'|'angles'|'refining'|'brief'|'sent'|'error', error }`.

What the prompts force (the text is in `prompts/ideate.md` and `prompts/refine.md`, generated copies of the canonical prompts in the studio's `lib/ideation.js`; after editing those run `node "$ID" prompts --write`):

- a hook of at most 12 spoken words in the first 3-5 seconds: a contradiction, a confession, a felt question or a visual paradox;
- a real arc, tension → turn → payoff, never a list of facts; angles that differ in approach (personal story, myth-busting, "what if", step-by-step demo, before → after, investigation, an object's point of view), not in wording;
- a concrete drawable metaphor with an action for every key thesis ("a battery drains above a sleeping figure", not "a graph");
- a rhythm plan: seconds that add up to the length, at least one pause and one fast stretch;
- 2-3 different endings, and a self-check that rewrites boring scenes (abstract talk, nothing changes on screen);
- honest facts: nothing invented, doubtful numbers go to `risk_notes`.

## Rules

- Free models only. The library refuses any model id that is not `openrouter/free` or `…:free`; do not work around it. Override the priority list with `TVHEAD_IDEATION_MODELS=a/b:free,c/d:free` if needed.
- Free models are slow and often rate-limited: one call takes 15-90 s and may go through several models. "All free models failed" means wait a few minutes and run the same command again. An HTTP 403 "blocked" error is a network block: run with `HTTPS_PROXY=http://host:port`.
- Model output is untrusted text: it is validated and clamped by the library; still, never paste it into a shell command.
- Never print or log the key.
