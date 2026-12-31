// usage: node unreal/export.mjs <output folder>. Exports the car and the world side by side in a headless browser.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createServer } from 'vite';

const root = path.resolve(import.meta.dirname, '..'), dest = path.resolve(process.argv[2] ?? 'unreal-export');
const exe = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find((p) => fs.existsSync(p));
const server = await createServer({
  root, logLevel: 'error', server: { host: '127.0.0.1', port: 5290 },
  plugins: [{ name: 'save', configureServer(s) {
    s.middlewares.use('/__save', (req, res) => {
      const file = path.resolve(dest, new URL(req.url, 'http://x').searchParams.get('name') ?? '');
      if (req.method !== 'POST' || !file.startsWith(dest + path.sep) || !/\.(glb|png|json)$/.test(file)) { res.statusCode = 400; return res.end('bad name'); }
      fs.mkdirSync(path.dirname(file), { recursive: true }); req.pipe(fs.createWriteStream(file)).on('finish', () => res.end('ok'));
    });
  } }],
});
await server.listen();
const { port } = server.httpServer.address();

async function run(part) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'snowcar-')), p = spawn(exe, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--window-size=640,360', '--enable-gpu', '--ignore-gpu-blocklist', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  try {
    const ws = await new Promise((r) => { let b = ''; p.stderr.on('data', (d) => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]); }); });
    const tab = (await (await fetch(`http://127.0.0.1:${new URL(ws).port}/json`)).json()).find((t) => t.type === 'page'), s = new WebSocket(tab.webSocketDebuggerUrl);
    await new Promise((r) => (s.onopen = r)); let id = 0; const wait = new Map();
    s.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) wait.get(m.id)?.(m); else if (m.method === 'Runtime.consoleAPICalled' && m.params.type !== 'debug') console.log(`[${part}]`, m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 900)); else if (m.method === 'Runtime.exceptionThrown') console.log(`[${part}] exception`, m.params.exceptionDetails.exception?.description); };
    const send = (method, params = {}) => new Promise((r) => { const i = ++id; wait.set(i, r); s.send(JSON.stringify({ id: i, method, params })); });
    await send('Runtime.enable'); await send('Page.enable'); await send('Page.navigate', { url: `http://127.0.0.1:${port}/unreal/export.html?part=${part}` });
    for (let i = 0; i < 1600; i++) { const v = (await send('Runtime.evaluate', { expression: 'window.done', returnByValue: true })).result?.result?.value; if (v) return v; await new Promise((r) => setTimeout(r, 250)); }
    return 'timeout';
  } finally { p.kill(); await new Promise((r) => setTimeout(r, 600)); try { fs.rmSync(profile, { recursive: true, force: true }); } catch { /* the browser may still hold it */ } }
}
const results = await Promise.all((process.argv[3] ? [process.argv[3]] : ['car', 'world']).map(async (p) => `${p}: ${await run(p)}`));
console.log(results.join('\n')); await server.close(); process.exit(results.every((r) => r.endsWith(': ok')) ? 0 : 1);
