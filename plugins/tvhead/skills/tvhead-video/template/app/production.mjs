// Save uploaded media before handing a self-contained brief to an author.
import { randomUUID } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync, mkdirSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { jobDir } from './jobs.mjs';
import { attachToJob, listLibrary } from './library.mjs';
import { normalizeProduction } from '../lib/production.mjs';

const bad = (code, message) => Object.assign(new Error(message), { code });
const audioExtensions = { wav: 'wav', mp3: 'mp3', m4a: 'm4a', aac: 'aac', flac: 'flac', ogg: 'ogg', webm: 'webm' };
export function prepareProduction(raw, languages, motion) {
  if (!raw) return null;
  const settings = normalizeProduction(raw);
  if (motion && (settings.presenter.source !== 'none' || settings.narration.mode !== 'fish')) {
    throw bad('motion_production', 'This Remotion preset does not use the studio presenter or recording controls. Select an integrated template to use them.');
  }
  if (settings.presenter.source === 'library') {
    const item = listLibrary().find(card => card.id === settings.presenter.id && card.kind === 'character');
    if (!item || !(item.presenter || item.images?.length)) throw bad('presenter_missing', 'Choose a saved presenter with an image or a character design.');
  }
  if (settings.presenter.source !== 'none' && settings.presenter.placement === 'selected' && !settings.presenter.scenes.length) {
    throw bad('presenter_scenes', 'Enter at least one scene number.');
  }
  let stage;
  const files = [];
  const cleanup = () => { if (stage) rmSync(stage, { recursive: true, force: true }); };
  try {
    if (settings.narration.mode === 'recorded') {
      stage = mkdtempSync(path.join(tmpdir(), 'tvhead-audio-'));
      for (const lang of languages) {
        const input = raw.recordings?.[lang], ext = path.extname(String(input?.name || '')).slice(1).toLowerCase();
        if (!Object.hasOwn(audioExtensions, ext) || typeof input.data !== 'string') throw bad('recording_missing', 'Upload an audio file for ' + lang.toUpperCase());
        const match = input.data.match(/^data:[^;,]*;base64,([A-Za-z0-9+/=]+)$/);
        const bytes = match && Buffer.from(match[1], 'base64');
        if (!bytes || bytes.length < 16 || bytes.length > 30 * 1048576) throw bad('recording_invalid', 'Audio must be a readable file up to 30 MB.');
        const part = path.join(stage, randomUUID() + '.' + audioExtensions[ext]);
        writeFileSync(part, bytes);
        const result = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=codec_type:format=duration', '-of', 'json', part], { encoding: 'utf8', windowsHide: true, timeout: 8000 });
        const info = result.status === 0 && JSON.parse(result.stdout);
        const duration = Number(info?.format?.duration);
        if (!info?.streams?.some(s => s.codec_type === 'audio') || !Number.isFinite(duration) || duration < .25 || duration > 600) {
          throw bad('recording_invalid', 'Use a readable audio recording between 0.25 seconds and 10 minutes.');
        }
        files.push({ lang, part, file: 'recordings/' + lang + '.' + ext, duration });
      }
      settings.narration.recordings = Object.fromEntries(files.map(({ lang, file, duration }) => [lang, { file, duration }]));
    }
    return {
      settings,
      save(id) {
        if (settings.presenter.source === 'library') {
          const [item] = attachToJob(id, [settings.presenter.id]);
          Object.assign(settings.presenter, { name: item.title, design: item.presenter, images: item.images });
        }
        if (files.length) {
          mkdirSync(path.join(jobDir(id), 'recordings'), { recursive: true });
          for (const { part, file } of files) copyFileSync(part, path.join(jobDir(id), file));
        }
      },
      cleanup,
    };
  } catch (error) { cleanup(); throw error; }
}
