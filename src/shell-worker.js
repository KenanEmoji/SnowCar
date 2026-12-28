import { meshShell } from './niva-shell.js';

const m = meshShell();
postMessage(m, [m.position.buffer, m.normal.buffer, m.inside.buffer, m.index.buffer]);
