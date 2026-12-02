// Load local settings before the server and bridge resolve tool paths.
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { STUDIO } from './jobs.mjs';

const envFile = path.join(STUDIO, '.env');
if (existsSync(envFile)) for (const line of readFileSync(envFile, 'utf8').split(/\r?\n/)) {
  const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/); if (m && !process.env[m[1]]) process.env[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
}
