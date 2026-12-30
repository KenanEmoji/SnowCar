// usage: node docs/plan/make/shoot.mjs [name ...]. Pictures of the browser game for the plan: how it was and how it should become.
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { createServer } from 'vite';
const root = path.resolve(import.meta.dirname, '../../..'), out = path.join(root, 'docs/plan/img'), only = process.argv.slice(2);
const server = await createServer({ root, logLevel: 'error', server: { host: '127.0.0.1', port: 5291 }, plugins: [{ name: 'pose', enforce: 'pre', transform(code, id) {
  if (id.includes('/src/driver.js')) return code.replace('this.cabin = cabin;', 'this.cabin = cabin; globalThis.__driver = this;').replace('this.onRim(1.42 - wheel', 'this.onRim((globalThis.__at ?? ((s, w) => 1.42 + s * w))(-1, wheel)').replace('this.onRim(1.42 + wheel', 'this.onRim((globalThis.__at ?? ((s, w) => 1.42 + s * w))(1, wheel)'); } }] });
await server.listen(); const { port } = server.httpServer.address();
const exe = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find((p) => fs.existsSync(p));
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'snowcar-')), p = spawn(exe, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--window-size=1600,900', '--force-device-scale-factor=2', '--enable-gpu', '--mute-audio', 'about:blank']);
try {
  const ws = await new Promise((r) => { let b = ''; p.stderr.on('data', (d) => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]); }); });
  const tab = (await (await fetch(`http://127.0.0.1:${new URL(ws).port}/json`)).json()).find((t) => t.type === 'page'), s = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => (s.onopen = r));
  let id = 0; const wait = new Map(); s.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) wait.get(m.id)?.(m); else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) console.log(m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 900)); };
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; wait.set(i, r); s.send(JSON.stringify({ id: i, method, params })); });
  const run = async (expression) => { const r = (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result; if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result.value; };
  await send('Runtime.enable'); await send('Page.enable'); await send('Page.navigate', { url: `http://127.0.0.1:${port}/` });
  for (let i = 0; i < 160 && !(await run('!!window.__game')); i++) await new Promise((r) => setTimeout(r, 250));
  console.log(await run(`import('/docs/plan/make/shots.js').then((m) => m.setup())`));
  const names = await run(`import('/docs/plan/make/shots.js').then((m) => Object.keys(m.shots))`);
  for (const n of names.filter((n) => !only.length || only.includes(n))) { const b = await run(`import('/docs/plan/make/shots.js').then((m) => m.take('${n}'))`); fs.writeFileSync(path.join(out, `${n}.jpg`), Buffer.from(b.split(',')[1], 'base64')); console.log(n, await run('JSON.stringify(window.__note ?? 0)'), Math.round(b.length * 0.75 / 1024), 'KB'); }
} catch (e) { console.log('failed:', String(e).slice(0, 1500)); } finally { p.kill(); await server.close(); await new Promise((r) => setTimeout(r, 500)); try { fs.rmSync(profile, { recursive: true, force: true }); } catch { /* still held */ } process.exit(0); }
