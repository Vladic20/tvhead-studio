#!/usr/bin/env node
// Export an approved studio job as a package for Claude Code.
//   node export-claude.mjs <jobId> [--studio <dir>] [--run] [--open]
//   --run   hand the job to the Claude chat session through the running app (brief.engine = "session")
//   --open  open the package folder in the file manager
import { main } from './export-codex.mjs';
await main('claude');
